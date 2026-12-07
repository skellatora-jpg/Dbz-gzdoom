// DBZPlayer — Milestone 1 stub. Milestone 2 adds dash, ki-hover, ki meter and the custom arsenal.
class DBZPlayer : DoomPlayer
{
	Default
	{
		Player.DisplayName "RRA Trooper";
		Player.JumpZ 10;			// clears 32u fences into the out-of-bounds wastes
		Player.StartItem "Pistol";
		Player.StartItem "Fist";
		Player.StartItem "Clip", 50;
	}
}
