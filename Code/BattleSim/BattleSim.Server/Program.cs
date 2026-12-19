using System;
using System.Globalization;
using System.Threading;
using System.Threading.Tasks;
using BattleSim.Server;

// BattleSim's battle server: `BattleSim.Server [--port 7420] [--turn-seconds 20] [--profiles profiles.json]`,
// until Ctrl+C. The profiles file is made on the first profile registered.
int port = 7420;
float turnSeconds = Battle.TurnSeconds;
string profiles = "profiles.json";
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
        case "--profiles" when next.Length > 0:
            profiles = next;
            i++;
            break;
        default:
            Console.Error.WriteLine("usage: BattleSim.Server [--port 7420] [--turn-seconds 20] [--profiles profiles.json]");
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
    log: line => Console.WriteLine(DateTime.Now.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "  " + line),
    profiles: ProfileStore.Open(profiles));
server.Start();
Console.WriteLine($"{server.Profiles.Count} profiles in {System.IO.Path.GetFullPath(profiles)}");
try
{
    await Task.Delay(Timeout.Infinite, stop.Token);
}
catch (OperationCanceledException)
{
}

Console.WriteLine("stopping");
return 0;
