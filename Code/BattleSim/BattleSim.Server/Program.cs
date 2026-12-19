using System;
using System.Globalization;
using System.Threading;
using System.Threading.Tasks;
using BattleSim.Server;

// BattleSim's battle server: `BattleSim.Server [--port 7420] [--turn-seconds 20]`, until Ctrl+C.
int port = 7420;
float turnSeconds = Battle.TurnSeconds;
for (int i = 0; i < args.Length; i++)
{
    string next = (i + 1 < args.Length) ? args[i + 1] : "";
    switch (args[i])
    {
        case "--port" when int.TryParse(next, out int p) && (p is > 0 and < 65536):
            port = p;
            i++;
            break;
        case "--turn-seconds" when float.TryParse(next, NumberStyles.Float, CultureInfo.InvariantCulture, out float s) && (s > 0.0f):
            turnSeconds = s;
            i++;
            break;
        default:
            Console.Error.WriteLine("usage: BattleSim.Server [--port 7420] [--turn-seconds 20]");
            return 2;
    }
}

using CancellationTokenSource stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;
    stop.Cancel();
};

await using BattleServer server = new BattleServer(port, turnSeconds,
    log: line => Console.WriteLine(DateTime.Now.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "  " + line));
server.Start();
try
{
    await Task.Delay(Timeout.Infinite, stop.Token);
}
catch (OperationCanceledException)
{
}

Console.WriteLine("stopping");
return 0;
