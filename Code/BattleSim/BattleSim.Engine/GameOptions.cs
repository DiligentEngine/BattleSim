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
}
