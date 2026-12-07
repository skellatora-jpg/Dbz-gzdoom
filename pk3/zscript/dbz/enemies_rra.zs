// Red Ribbon Army & civilians — Milestone 1 placeholders (replaced in Milestone 3).
class DBZ_RRARifleman : ShotgunGuy   { Default { Tag "RRA Rifleman"; } }
class DBZ_RRATraitor  : ZombieMan    { Default { Tag "RRA Traitor"; Health 120; +FRIENDLY; -COUNTKILL; } }
class DBZ_RiotTrooper : ChaingunGuy  { Default { Tag "RRA Riot Trooper"; Health 150; } }
class DBZ_ReconDrone  : LostSoul     { Default { Tag "RRA Recon Drone"; } }
class DBZ_BattleMech  : Arachnotron  { Default { Tag "RRA Battle Jacket Mech"; Health 900; } }
class DBZ_Civilian    : ZombieMan
{
	Default { Tag "West City Civilian"; Health 20; +FRIENDLY; +FRIGHTENED; -COUNTKILL; }
	States { Missile: Goto See; }
}
