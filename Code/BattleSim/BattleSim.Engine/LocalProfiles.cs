using System;
using System.Collections.Generic;
using System.Globalization;
using Diligent.Engine.Run;

/// A profile this game keeps: one the battle server made for it, at that server. Key is the
/// game's own name for it (a GUID made here), so two servers' ids never meet and the per-player
/// saves can follow it.
public sealed record LocalProfile(string Key, string Server, string Id, string Token, string Name, int Wins, int Losses, long Used);

/// The profiles in the run's global store, which every player shares: each under its own keys
/// (profile.<key>.server, .id, .token, .name, .wins, .losses, .used), so two runs that each add one
/// change different keys; and the last one played as under online.lastProfile.
public static class LocalProfiles
{
    private const string Prefix = "profile.";
    private const string ServerSuffix = ".server";
    private const string LastKey = "online.lastProfile";

    /// A server's address as profiles are filed under it: trimmed, lower case.
    public static string ServerKey(string address) => address.Trim().ToLowerInvariant();

    /// The profiles kept for `server`, the last played first.
    public static List<LocalProfile> For(RunSaves? saves, string server)
    {
        List<LocalProfile> found = [];
        if (saves == null)
        {
            return found;
        }

        string wanted = ServerKey(server);
        Diligent.Settings.SaveValues values = saves.Global.Values;
        List<string> keys = [];
        for (int i = 0; i < values.Count; i++)
        {
            string k = values[i].Key;
            if (k.StartsWith(Prefix, StringComparison.Ordinal) && k.EndsWith(ServerSuffix, StringComparison.Ordinal)
                && (values[i].TextValue == wanted))
            {
                keys.Add(k[Prefix.Length..^ServerSuffix.Length]);
            }
        }

        SaveStore store = saves.GlobalStore();
        foreach (string key in keys)
        {
            string id = store.GetString(Field(key, "id"), "");
            string token = store.GetString(Field(key, "token"), "");
            if ((id.Length == 0) || (token.Length == 0))
            {
                continue; // half written: not a profile
            }

            found.Add(new LocalProfile(key, wanted, id, token, store.GetString(Field(key, "name"), "?"),
                store.GetInt(Field(key, "wins"), 0), store.GetInt(Field(key, "losses"), 0),
                long.TryParse(store.GetString(Field(key, "used"), "0"), NumberStyles.Integer, CultureInfo.InvariantCulture, out long used) ? used : 0));
        }

        string last = store.GetString(LastKey, "");
        found.Sort((a, b) => (a.Key == last) ? -1 : (b.Key == last) ? 1 : b.Used.CompareTo(a.Used));
        return found;
    }

    /// Keeps the profile `made` (register's answer, token included) for `server`.
    public static LocalProfile Add(RunSaves? saves, string server, NetProfile made)
    {
        LocalProfile kept = new LocalProfile(Guid.NewGuid().ToString("N"), ServerKey(server), made.Id, made.Token ?? "",
            made.Name, made.Wins, made.Losses, DateTimeOffset.UtcNow.ToUnixTimeSeconds());
        if (saves != null)
        {
            SaveStore store = saves.GlobalStore();
            store.SetString(Field(kept.Key, "id"), kept.Id);
            store.SetString(Field(kept.Key, "token"), kept.Token);
            Write(store, kept);
            store.SetString(Field(kept.Key, "server"), kept.Server); // last: what marks it a profile
            store.SetString(LastKey, kept.Key);
            _ = store.Flush();
        }

        return kept;
    }

    /// The profile as the server last told it (its name and record), and played as now.
    public static LocalProfile Update(RunSaves? saves, LocalProfile kept, NetProfile? told)
    {
        LocalProfile now = kept with
        {
            Name = told?.Name ?? kept.Name, Wins = told?.Wins ?? kept.Wins, Losses = told?.Losses ?? kept.Losses,
            Used = DateTimeOffset.UtcNow.ToUnixTimeSeconds(),
        };
        if (saves != null)
        {
            SaveStore store = saves.GlobalStore();
            Write(store, now);
            store.SetString(LastKey, now.Key);
            _ = store.Flush();
        }

        return now;
    }

    /// Points the save slots at `profile`'s own (players/<key>/), or back at the slots outside any
    /// player (null: local play); the global store, with these profiles, is shared either way.
    public static void Use(RunSaves? saves, LocalProfile? profile)
    {
        if ((saves != null) && !saves.SetPlayer(profile?.Key ?? ""))
        {
            Diligent.Core.Logging.GlobalLogger.Log(Diligent.Core.Logging.LogLevel.Warning,
                $"BattleSim: no slots of its own for profile {profile?.Name} (SetPlayer refused its key)");
        }
    }

    /// Forgets a profile the server no longer has, and deletes its slots.
    public static void Forget(RunSaves? saves, LocalProfile kept)
    {
        if (saves == null)
        {
            return;
        }

        Use(saves, null); // a player's slots cannot be deleted while they are the ones in use
        _ = saves.DeletePlayer(kept.Key);

        SaveStore store = saves.GlobalStore();
        foreach (string field in (string[])["server", "id", "token", "name", "wins", "losses", "used"])
        {
            store.Remove(Field(kept.Key, field));
        }

        if (store.GetString(LastKey, "") == kept.Key)
        {
            store.Remove(LastKey);
        }

        _ = store.Flush();
    }

    private static void Write(SaveStore store, LocalProfile p)
    {
        store.SetString(Field(p.Key, "name"), p.Name);
        store.SetInt(Field(p.Key, "wins"), p.Wins);
        store.SetInt(Field(p.Key, "losses"), p.Losses);
        store.SetString(Field(p.Key, "used"), p.Used.ToString(CultureInfo.InvariantCulture));
    }

    private static string Field(string key, string field) => Prefix + key + "." + field;
}
