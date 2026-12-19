using System;
using System.IO;
using System.Net.Sockets;
using System.Net.WebSockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace BattleSim.Server;

/// One player's WebSocket: what it says arrives in Inbox (a message per frame; a frame that is no
/// message is answered with an error and dropped), and Send writes one message as one binary
/// frame. Inbox completes when the socket closes.
public sealed class Connection : IAsyncDisposable
{
    // The largest message a player may send: a join with its team is well under it.
    private const int MaxMessage = 4096;

    private readonly TcpClient m_tcp;
    private readonly WebSocket m_socket;
    private readonly SemaphoreSlim m_sending = new SemaphoreSlim(1, 1);
    private readonly Channel<NetMessage> m_inbox = Channel.CreateUnbounded<NetMessage>();

    /// The read loop: it runs until the peer's close arrives (also after ours went out), so what
    /// the peer sent last is read before the socket goes; a socket closed with bytes unread is
    /// reset, and the peer loses what it had not read yet (the "over").
    private readonly Task m_reading;

    private Connection(TcpClient tcp, WebSocket socket)
    {
        m_tcp = tcp;
        m_socket = socket;
        m_reading = Task.Run(ReadAsync);
    }

    public ChannelReader<NetMessage> Inbox => m_inbox.Reader;

    public bool IsOpen => m_socket.State == WebSocketState.Open;

    /// Upgrades a freshly accepted client to a WebSocket (RFC 6455's handshake: any path, no
    /// subprotocol); null, with the client closed, when it does not ask for one.
    public static async Task<Connection?> AcceptAsync(TcpClient tcp, CancellationToken cancel)
    {
        try
        {
            NetworkStream stream = tcp.GetStream();
            string? key = null;
            bool upgrade = false;
            using (CancellationTokenSource timeout = CancellationTokenSource.CreateLinkedTokenSource(cancel))
            {
                timeout.CancelAfter(TimeSpan.FromSeconds(10));
                foreach (string line in (await ReadHeadAsync(stream, timeout.Token)).Split("\r\n"))
                {
                    int colon = line.IndexOf(':', StringComparison.Ordinal);
                    if (colon <= 0)
                    {
                        continue;
                    }

                    string name = line[..colon].Trim();
                    string value = line[(colon + 1)..].Trim();
                    if (name.Equals("Sec-WebSocket-Key", StringComparison.OrdinalIgnoreCase))
                    {
                        key = value;
                    }
                    else if (name.Equals("Upgrade", StringComparison.OrdinalIgnoreCase))
                    {
                        upgrade = value.Equals("websocket", StringComparison.OrdinalIgnoreCase);
                    }
                }
            }

            if (!upgrade || string.IsNullOrEmpty(key))
            {
                byte[] refuse = Encoding.ASCII.GetBytes("HTTP/1.1 426 Upgrade Required\r\nUpgrade: websocket\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
                await stream.WriteAsync(refuse, cancel);
                tcp.Dispose();
                return null;
            }

            string accept = Convert.ToBase64String(SHA1.HashData(Encoding.ASCII.GetBytes(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")));
            byte[] reply = Encoding.ASCII.GetBytes("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + "\r\n\r\n");
            await stream.WriteAsync(reply, cancel);
            WebSocket socket = WebSocket.CreateFromStream(stream, new WebSocketCreationOptions
            {
                IsServer = true,
                KeepAliveInterval = TimeSpan.FromSeconds(20),
            });
            return new Connection(tcp, socket);
        }
        catch (Exception e) when (e is IOException or SocketException or OperationCanceledException or InvalidDataException)
        {
            tcp.Dispose();
            return null;
        }
    }

    /// The request's head, up to its blank line (8 KiB at most).
    private static async Task<string> ReadHeadAsync(NetworkStream stream, CancellationToken cancel)
    {
        byte[] buffer = new byte[8192];
        int used = 0;
        while (true)
        {
            if (used == buffer.Length)
            {
                throw new InvalidDataException("the request's head is too long");
            }

            // A byte at a time: what follows the head is the socket's, not the head's.
            int read = await stream.ReadAsync(buffer.AsMemory(used, 1), cancel);
            if (read == 0)
            {
                throw new InvalidDataException("closed before the request's head ended");
            }

            used++;
            if ((used >= 4) && (buffer[used - 4] == '\r') && (buffer[used - 3] == '\n') && (buffer[used - 2] == '\r') && (buffer[used - 1] == '\n'))
            {
                return Encoding.ASCII.GetString(buffer, 0, used);
            }
        }
    }

    public async Task SendAsync(NetMessage message)
    {
        byte[] bytes = message.ToBytes();
        await m_sending.WaitAsync();
        try
        {
            if (IsOpen)
            {
                await m_socket.SendAsync(bytes, WebSocketMessageType.Binary, true, CancellationToken.None);
            }
        }
        catch (Exception e) when (e is WebSocketException or IOException or ObjectDisposedException)
        {
            // Gone: its reader completes the inbox.
        }
        finally
        {
            m_sending.Release();
        }
    }

    private async Task ReadAsync()
    {
        byte[] buffer = new byte[MaxMessage];
        try
        {
            while (m_socket.State is WebSocketState.Open or WebSocketState.CloseSent)
            {
                int used = 0;
                ValueWebSocketReceiveResult result;
                bool tooLong = false;
                do
                {
                    if (used == buffer.Length)
                    {
                        tooLong = true;
                        used = 0; // read on to the frame's end, keeping none of it
                    }

                    result = await m_socket.ReceiveAsync(buffer.AsMemory(used), CancellationToken.None);
                    used += result.Count;
                }
                while (!result.EndOfMessage && (result.MessageType != WebSocketMessageType.Close));

                if (result.MessageType == WebSocketMessageType.Close)
                {
                    break;
                }

                NetMessage? message = tooLong ? null : NetMessage.Parse(buffer.AsSpan(0, used));
                if (m_socket.State != WebSocketState.Open)
                {
                    continue; // closing: read to the peer's close, keeping nothing
                }

                if (message == null)
                {
                    await SendAsync(new NetMessage { Type = "error", Text = "not a message" });
                    continue;
                }

                await m_inbox.Writer.WriteAsync(message);
            }
        }
        catch (Exception e) when (e is WebSocketException or IOException or ObjectDisposedException)
        {
        }

        m_inbox.Writer.TryComplete();
    }

    public async ValueTask DisposeAsync()
    {
        try
        {
            if (m_socket.State == WebSocketState.Open)
            {
                using CancellationTokenSource timeout = new CancellationTokenSource(TimeSpan.FromSeconds(2));
                await m_socket.CloseOutputAsync(WebSocketCloseStatus.NormalClosure, "", timeout.Token);
                await m_reading.WaitAsync(timeout.Token); // the peer's close, or the time out
            }
        }
        catch (Exception e) when (e is WebSocketException or IOException or OperationCanceledException or ObjectDisposedException)
        {
        }

        m_socket.Dispose();
        m_tcp.Dispose();
        m_sending.Dispose();
    }
}

