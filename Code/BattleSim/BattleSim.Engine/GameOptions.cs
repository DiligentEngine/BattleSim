/// What one run of the game keeps between its scenes: the HUD's Auto and speed, and the test
/// scene's picks. The game's run behaviour owns it, so two runs in one process (the editor's Play
/// New Instance) each have their own.
public sealed class GameOptions
{
    public bool Auto { get; set; }

    public int Speed { get; set; } = 1;

    /// The test scene's unit and target, once picked there (until then its properties say).
    public string TestMine { get; set; } = "Pip";

    public string TestTarget { get; set; } = "Golem";

    public bool TestPicked { get; set; }

    /// The battle server online play uses ("host", "host:port" or "ws://..."): the game's choice
    /// as Online opens (BATTLESIM_SERVER, else OnlineLink.DefaultServer); empty, the scene's own.
    public string Server { get; set; } = "";

    /// The profile to play online as, once chosen (or made: register's answer, kept).
    public LocalProfile? Profile { get; set; }

    /// The name for a new profile, when Online is to make one before it joins.
    public string? NewName { get; set; }
}
