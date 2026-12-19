using System;
using System.Collections.Generic;
using System.Globalization;
using Diligent.Net;
using Diligent.Net.WebSocket;

/// The game's line to the battle server (BattleSim.Server): one WebSocket, a NetMessage to a
/// binary frame each way. Polled from the battle's update: Poll hands over what has arrived.
/// Natively the server's name is looked up as it is made (blocking); a browser does its own.
public sealed class OnlineLink : IDisposable
{
    private readonly WebSocketClientSocket? m_socket;
    private readonly List<byte> m_frame = [];
    private string m_failure = "";

    /// Dials `address`: "host" or "host:port" (port 7420 when unsaid), or a URL,
    /// "ws://host:port/path" or "wss://..." (80 or 443 when unsaid);
    /// a "wss://" address goes over `tls` (the run's, ApplicationRun.TlsBackend).
    public OnlineLink(string address, Diligent.Net.Tls.ITlsBackend? tls = null)
    {
        Address = address;
        WebSocketClientConfig? config = Parse(address);
        if (config == null)
        {
            m_failure = "'" + address + "' is not a server address";
            return;
        }

        config.Tls = tls;
        m_socket = new WebSocketClientSocket(config);
    }

    public string Address { get; }

    /// The battle server when nothing names one: the public one (Tools/deploy). A server run here
    /// is BATTLESIM_SERVER=localhost:7420.
    public const string DefaultServer = "wss://battlesim.diligentengine.net";

    /// The server to use: BATTLESIM_SERVER when set, else `configured`.
    public static string ResolveServer(string configured) =>
        Environment.GetEnvironmentVariable("BATTLESIM_SERVER") is { Length: > 0 } set ? set : configured;

    /// Made and not failed (sends before the upgrade completes wait for it).
    public bool IsOpen => (m_socket != null) && m_socket.IsOpen;

    /// Why the line failed or closed, said for a person; empty while it lives.
    public string Failure => (m_socket != null) ? m_socket.Failure : m_failure;

    public void Send(NetMessage message)
    {
        if (IsOpen)
        {
            m_socket!.Send(WebSocketClientSocket.ServerEndpoint, message.ToBytes());
        }
    }

    /// The messages that have arrived since the last poll, in order (frames that are no message
    /// skipped).
    public List<NetMessage> Poll()
    {
        List<NetMessage> arrived = [];
        while ((m_socket != null) && m_socket.Receive(out _, m_frame))
        {
            NetMessage? m = NetMessage.Parse(m_frame.ToArray());
            if (m != null)
            {
                arrived.Add(m);
            }
        }

        return arrived;
    }

    public void Dispose() => m_socket?.Dispose();

    private static WebSocketClientConfig? Parse(string address)
    {
        string text = address.Trim();
        bool secure = false;
        // A URL's port is the web's when unsaid (443, 80); a bare host's the battle server's own.
        ushort port = 7420;
        if (text.StartsWith("wss://", StringComparison.OrdinalIgnoreCase))
        {
            secure = true;
            port = 443;
            text = text[6..];
        }
        else if (text.StartsWith("ws://", StringComparison.OrdinalIgnoreCase))
        {
            port = 80;
            text = text[5..];
        }

        string path = "/";
        int slash = text.IndexOf('/', StringComparison.Ordinal);
        if (slash >= 0)
        {
            path = text[slash..];
            text = text[..slash];
        }

        int colon = text.LastIndexOf(':');
        if (colon >= 0)
        {
            if (!ushort.TryParse(text[(colon + 1)..], NumberStyles.None, CultureInfo.InvariantCulture, out port) || (port == 0))
            {
                return null;
            }

            text = text[..colon];
        }

        if ((text.Length == 0) || !WebSocketClientConfig.IsRequestTextSafe(text) || !WebSocketClientConfig.IsRequestTextSafe(path))
        {
            return null;
        }

        return new WebSocketClientConfig { Host = text, Port = port, Path = path, Secure = secure };
    }
}
