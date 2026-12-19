/// The battle's random numbers: SplitMix64, the same sequence from the same seed on every machine
/// and runtime (System.Random's sequence is not promised), so a battle replays from its seed and
/// its commands, and two peers in lockstep (or a server and a client) agree.
public sealed class BattleRng
{
    private ulong m_state;

    public BattleRng(ulong seed) => m_state = seed;

    /// Where it is, to save and restore with a battle.
    public ulong State
    {
        get => m_state;
        set => m_state = value;
    }

    public ulong NextULong()
    {
        ulong z = m_state += 0x9E3779B97F4A7C15UL;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
        return z ^ (z >> 31);
    }

    /// 0 to `count` - 1.
    public int Next(int count) => (count <= 1) ? 0 : (int)(NextULong() % (ulong)count);

    /// Whether a roll of `chance` (0 to 1) comes up; 1 always does, without a roll.
    public bool Roll(float chance)
    {
        if (chance >= 1.0f)
        {
            return true;
        }

        return (chance > 0.0f) && ((NextULong() >> 40) < (ulong)(chance * (1UL << 24)));
    }
}
