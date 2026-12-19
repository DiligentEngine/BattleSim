using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;

namespace BattleSim.Server;

/// The server's player profiles: an id, a name and a record each, kept in one JSON file (none:
/// in memory only, as the tests run). A profile is claimed by its token, which only the game that
/// registered it is told: the file keeps the token's hash, not the token.
public sealed class ProfileStore
{
    private sealed class Entry
    {
        public string Id { get; set; } = "";
        public string Name { get; set; } = "";
        public string TokenHash { get; set; } = "";
        public int Wins { get; set; }
        public int Losses { get; set; }
        public long Created { get; set; }
    }

    private static readonly JsonSerializerOptions s_json = new JsonSerializerOptions
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        WriteIndented = true,
    };

    private readonly Dictionary<string, Entry> m_entries = new Dictionary<string, Entry>(StringComparer.Ordinal);
    private readonly Lock m_lock = new Lock();
    private readonly string? m_path;

    private ProfileStore(string? path) => m_path = path;

    /// The profiles in `path` (none yet when it does not exist); null `path`: in memory only.
    public static ProfileStore Open(string? path)
    {
        ProfileStore store = new ProfileStore(path);
        if ((path != null) && File.Exists(path))
        {
            List<Entry> entries = JsonSerializer.Deserialize<List<Entry>>(File.ReadAllText(path), s_json) ?? [];
            foreach (Entry e in entries.Where(e => e.Id.Length > 0))
            {
                store.m_entries[e.Id] = e;
            }
        }

        return store;
    }

    public int Count
    {
        get
        {
            lock (m_lock)
            {
                return m_entries.Count;
            }
        }
    }

    /// `name` as a profile keeps it (NetProfile.CleanName).
    public static string CleanName(string? name) => NetProfile.CleanName(name);

    /// A new profile named `name` (already clean, not empty), with its token: the only time the
    /// token is told.
    public NetProfile Register(string name)
    {
        string token = RandomNumberGenerator.GetHexString(64, lowercase: true);
        Entry e = new Entry
        {
            Id = Guid.NewGuid().ToString("N"),
            Name = name,
            TokenHash = Hash(token),
            Created = DateTimeOffset.UtcNow.ToUnixTimeSeconds(),
        };
        lock (m_lock)
        {
            m_entries[e.Id] = e;
            Save();
            return Public(e) with { Token = token };
        }
    }

    /// The profile `id` when `token` is its token; null otherwise (no such profile, or the wrong
    /// token: the caller is not told which).
    public NetProfile? SignIn(string? id, string? token)
    {
        if (string.IsNullOrEmpty(id) || string.IsNullOrEmpty(token))
        {
            return null;
        }

        lock (m_lock)
        {
            if (!m_entries.TryGetValue(id, out Entry? e))
            {
                return null;
            }

            byte[] said = Encoding.ASCII.GetBytes(Hash(token));
            byte[] kept = Encoding.ASCII.GetBytes(e.TokenHash);
            return CryptographicOperations.FixedTimeEquals(said, kept) ? Public(e) : null;
        }
    }

    /// Counts a match's result for profile `id`: its record after it.
    public NetProfile? Record(string id, bool won)
    {
        lock (m_lock)
        {
            if (!m_entries.TryGetValue(id, out Entry? e))
            {
                return null;
            }

            if (won)
            {
                e.Wins++;
            }
            else
            {
                e.Losses++;
            }

            Save();
            return Public(e);
        }
    }

    private static NetProfile Public(Entry e) => new NetProfile(e.Id, e.Name, e.Wins, e.Losses);

    private static string Hash(string token) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(token)));

    /// Writes the file whole (under m_lock): a temporary file moved over it, so a crash mid-write
    /// leaves the old one.
    private void Save()
    {
        if (m_path == null)
        {
            return;
        }

        string? folder = Path.GetDirectoryName(Path.GetFullPath(m_path));
        if (folder != null)
        {
            _ = Directory.CreateDirectory(folder);
        }

        string temp = m_path + ".tmp";
        File.WriteAllText(temp, JsonSerializer.Serialize(m_entries.Values.OrderBy(e => e.Created).ToList(), s_json));
        File.Move(temp, m_path, overwrite: true);
    }
}
