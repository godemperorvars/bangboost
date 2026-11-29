"""
Seed the Supabase `characters` table with Zenless Zone Zero agents.

Roster compiled from public community sources (timesaver.gg and metammo.com,
cross-checked) as of late November 2026. New agents release every few weeks,
so add new rows to ROSTER below and re-run: the upsert inserts new agents and
updates existing ones (matched on `name`).

Run from the backend folder:  python seed_characters.py
Requires SUPABASE_URL and a SECRET key in SUPABASE_KEY (RLS blocks normal users
from writing to the catalog).
"""

import os

# (name, rarity, attribute, specialty, faction)
# rarity: S, A, or I (Pyrois is the only I-Rank agent per the sources used;
# one source lists Pyrois as "S (story)", so adjust if your data says otherwise)
ROSTER = [
    # --- Version 1.x ---
    ("Alexandrina Sebastiane", "S", "Electric", "Support", "Victoria Housekeeping Co."),
    ("Anby Demara", "A", "Electric", "Stun", "Cunning Hares"),
    ("Anton Ivanov", "A", "Electric", "Attack", "Belobog Heavy Industries"),
    ("Ben Bigger", "A", "Fire", "Defense", "Belobog Heavy Industries"),
    ("Billy Kid", "A", "Physical", "Attack", "Cunning Hares"),
    ("Corin Wickes", "A", "Physical", "Attack", "Victoria Housekeeping Co."),
    ("Ellen Joe", "S", "Ice", "Attack", "Victoria Housekeeping Co."),
    ("Grace Howard", "S", "Electric", "Anomaly", "Belobog Heavy Industries"),
    ("Koleda Belobog", "S", "Fire", "Stun", "Belobog Heavy Industries"),
    ("Luciana de Montefio", "A", "Fire", "Support", "Sons of Calydon"),
    ("Nekomiya Mana", "S", "Physical", "Attack", "Cunning Hares"),
    ("Nicole Demara", "A", "Ether", "Support", "Cunning Hares"),
    ("Piper Wheel", "A", "Physical", "Anomaly", "Sons of Calydon"),
    ("Soldier 11", "S", "Fire", "Attack", "Obol Squad"),
    ("Soukaku", "A", "Ice", "Support", "Hollow Special Operations Section 6"),
    ("Von Lycaon", "S", "Ice", "Stun", "Victoria Housekeeping Co."),
    ("Zhu Yuan", "S", "Ether", "Attack", "Criminal Investigation Special Response Team"),
    ("Qingyi", "S", "Electric", "Stun", "Criminal Investigation Special Response Team"),
    ("Jane Doe", "S", "Physical", "Anomaly", "Criminal Investigation Special Response Team"),
    ("Seth Lowell", "A", "Electric", "Defense", "Criminal Investigation Special Response Team"),
    ("Caesar King", "S", "Physical", "Defense", "Sons of Calydon"),
    ("Burnice White", "S", "Fire", "Anomaly", "Sons of Calydon"),
    ("Tsukishiro Yanagi", "S", "Electric", "Anomaly", "Hollow Special Operations Section 6"),
    ("Lighter", "S", "Fire", "Stun", "Sons of Calydon"),
    ("Asaba Harumasa", "S", "Electric", "Attack", "Hollow Special Operations Section 6"),
    ("Hoshimi Miyabi", "S", "Frost", "Anomaly", "Hollow Special Operations Section 6"),
    ("Astra Yao", "S", "Ether", "Support", "Stars of Lyra"),
    ("Evelyn Chevalier", "S", "Fire", "Attack", "Stars of Lyra"),
    ("Pulchra Fellini", "A", "Physical", "Stun", "Sons of Calydon"),
    ("Soldier 0 - Anby", "S", "Electric", "Attack", "Defense Force - Silver Squad"),
    ("Trigger", "S", "Electric", "Stun", "Obol Squad"),
    ("Vivian Banshee", "S", "Ether", "Anomaly", "Mockingbird"),
    ("Hugo Vlad", "S", "Ice", "Attack", "Mockingbird"),
    # --- Version 2.x ---
    ("Pan Yinhu", "A", "Physical", "Defense", "Yunkui Summit"),
    ("Yixuan", "S", "Auric Ink", "Rupture", "Yunkui Summit"),
    ("Ju Fufu", "S", "Fire", "Stun", "Yunkui Summit"),
    ("Ukinami Yuzuha", "S", "Physical", "Support", "Spook Shack"),
    ("Alice Thymefield", "S", "Physical", "Anomaly", "Spook Shack"),
    ("Seed", "S", "Electric", "Attack", "Obol Squad"),
    ("Orphie Magnusson & Magus", "S", "Fire", "Attack", "Obol Squad"),
    ("Komano Manato", "A", "Fire", "Rupture", "Spook Shack"),
    ("Lucia Elowen", "S", "Ether", "Support", "Spook Shack"),
    ("Yidhari Murphy", "S", "Ice", "Rupture", "Spook Shack"),
    ("Dialyn", "S", "Physical", "Stun", "Krampus Compliance Authority"),
    ("Banyue", "S", "Fire", "Rupture", "Krampus Compliance Authority"),
    ("Ye Shunguang", "S", "Honed Edge", "Attack", "Yunkui Summit"),
    ("Zhao", "S", "Ice", "Defense", "Krampus Compliance Authority"),
    ("Sunna", "S", "Physical", "Support", "Angels of Delusion"),
    ("Aria", "S", "Ether", "Anomaly", "Angels of Delusion"),
    ("Nangong Yu", "S", "Ether", "Stun", "Angels of Delusion"),
    ("Cissia", "S", "Electric", "Attack", "Metropolitan Order Division"),
    ("Promeia", "S", "Ice", "Anomaly", "Krampus Compliance Authority"),
    ("Starlight - Billy Kid", "S", "Physical", "Rupture", "Cunning Hares"),
    # --- Version 3.x ---
    ("Pyrois", "I", "Ether", "Attack", "Phaethon"),
    ("Velina Airgid", "S", "Wind", "Anomaly", "External Strategy Department"),
    ("Norma Hollowell", "S", "Fire", "Stun", "External Strategy Department"),
    ("Remielle Dan", "S", "Lumiflux", "Anomaly", "Covenant of Dayat"),
    ("Sigrid de L'Azur", "S", "Ice", "Attack", "Airspace Patrol Department"),
    ("Claret Flint", "S", "Electric", "Armorer", "Flint Workshop"),
    ("Roxy Ifrita Pryce", "S", "Wind", "Stun", "Flint Workshop"),
    ("Phoenix Reffaella", "S", "Fire", "Anomaly", "Krampus Compliance Authority"),
    ("Severian Lowell", "S", "Wind", "Attack", "Metropolitan Order Division"),
]


# Short role/synergy notes the chatbot reads when building teams.
# Sources: community guides (game8 and timesaver.gg tier/usage data), late Nov 2026.
# Notes starting with "UNVERIFIED:" cover agents whose kits I could not confirm
# from the sources used. Replace them with your own notes after checking in game.
# update notes on this file instead of the database
NOTES = {
    "Alexandrina Sebastiane": "Support that raises team PEN Ratio so attacks ignore more enemy DEF. Best in Shock-centric teams, for example with Grace Howard.",
    "Anby Demara": "Free early-game stunner. Her Special Attack deals a lot of Daze. Easy filler, outclassed by later S-rank stunners.",
    "Anton Ivanov": "Multi-hit Electric attacker in Burst Mode, stronger against Shock-affected enemies. Budget damage dealer.",
    "Ben Bigger": "Slow Defense unit that shields with his EX Special Attack. Useful in tough boss fights and pairs well with Koleda.",
    "Billy Kid": "Ranged Physical attacker, but Crouching Shot limits him to one stationary target. Budget damage dealer.",
    "Corin Wickes": "Single-target multi-hit Physical attacker with no AoE. Strong against stunned enemies, so pair with a stunner.",
    "Ellen Joe": "Mobile Ice attacker with strong normal attacks. Her ultimate works on any enemy size. Pairs well with Ice-friendly supports and stunners such as Lycaon, Soukaku and Lighter.",
    "Grace Howard": "Shock specialist. Shocked enemies take damage even when she is off-field, so pair her with an Attack unit. Fits Shock teams with Rina.",
    "Koleda Belobog": "Strong Fire stunner that boosts chain attack damage against stunned enemies. Better with Ben.",
    "Luciana de Montefio": "Off-field Support using Guard Boar summons. Exploded boars give team ATK buffs.",
    "Nekomiya Mana": "Mobile Physical AoE attacker, good against groups of weak enemies.",
    "Nicole Demara": "Free Ether Support that gathers enemies and lowers DEF. Weak against heavy enemies.",
    "Piper Wheel": "Physical Anomaly unit that builds her own Anomaly Buildup and stacks Power to boost party damage. Slow to set up.",
    "Soldier 11": "Fire attacker whose Fire Suppression boosts basic and dash damage. Strong against stunned enemies.",
    "Soukaku": "Ice Support giving ATK buffs, Ice DMG buffs and Freezing. Best on Ice teams.",
    "Von Lycaon": "Ice stunner with heavy Daze from basic attacks. Shreds Ice RES, so he excels on Ice teams.",
    "Zhu Yuan": "Ranged Ether shotgun attacker. Damage rises against stunned targets, so pair with a stunner.",
    "Qingyi": "Electric stunner with strong Daze from basic attacks. Subjugation raises her stun multiplier. Fits almost any team with an Attack unit.",
    "Jane Doe": "Mobile Physical Anomaly DPS built around Assault. Suits Assault-centric teams, or teams with another element so Disorder can trigger.",
    "Seth Lowell": "Electric Defense unit that shields. Shielded allies gain Anomaly Proficiency, so he suits Anomaly teams.",
    "Caesar King": "Physical Defense unit with a strong shield and high Impact for stunning. Her shield also grants ATK buffs.",
    "Burnice White": "Fire Anomaly specialist focused on Burn, with off-field Afterburn damage.",
    "Tsukishiro Yanagi": "Electric Anomaly unit that boosts Disorder damage for the whole squad. Works best with Anomaly units of different elements.",
    "Lighter": "Fire stunner that applies heavy Daze and gives Fire and Ice damage buffs. Best on Fire or Ice teams.",
    "Asaba Harumasa": "Mobile Electric attacker effective at any range. Bonus damage against stunned or Anomaly-affected enemies.",
    "Hoshimi Miyabi": "Frost Anomaly DPS built around Frostburn. Powerful, but her usage in recent data swings a lot by stage.",
    "Astra Yao": "Flexible Ether buffer for ATK and DMG. Lets teammates use chain attacks as assists, and her ultimate heals. Newer supports now fill many top team slots.",
    "Evelyn Chevalier": "Fire attacker that deals heavy damage through chain attacks. Good against groups and bosses.",
    "Pulchra Fellini": "Physical off-field stunner using Aftershock Daze, with increased Aftershock damage.",
    "Soldier 0 - Anby": "Electric attacker that builds White Thunder stacks for Aftershock damage. Best kept on-field.",
    "Trigger": "Long-range off-field Electric stunner using Aftershocks. Also rated as a supporter.",
    "Vivian Banshee": "Off-field Ether Anomaly unit whose Abloom boosts Disorder. Works best with a second Anomaly unit.",
    "Hugo Vlad": "Ice attacker that excels against stunned enemies, so pair with a stunner.",
    "Pan Yinhu": "Physical Defense unit who buffs Sheer Force for Rupture agents such as Yixuan. His ultimate provides healing.",
    "Yixuan": "Auric Ink Rupture DPS. Sheer Force damage ignores DEF. Technical to play. Strong with Dialyn and Lucia, and benefits from Pan Yinhu.",
    "Ju Fufu": "Fire off-field stunner who buffs team CRIT DMG, Chain ATK and ultimates, and refunds decibels to Attack and Rupture agents.",
    "Ukinami Yuzuha": "Physical Support buffing ATK, Anomaly DMG and Anomaly Buildup. The best support for Anomaly teams, for example with Velina or Phoenix.",
    "Alice Thymefield": "Physical Anomaly unit that triggers Assault often and boosts Disorder. Can also set off Disorder alongside other Physical units.",
    "Seed": "Electric attacker who also supports other Attack units. Hard to interrupt.",
    "Orphie Magnusson & Magus": "Fire attacker with strong off-field damage. Her EX Special Attack triggers Zeroed In, which buffs team ATK and ignores DEF.",
    "Komano Manato": "Fire Rupture unit that trades HP for damage. His Defensive Assist can lead into a Special Attack barrage.",
    "Lucia Elowen": "Ether Support with several team damage buffs, Aftershock triggers and healing. Pairs with Yixuan and Dialyn.",
    "Yidhari Murphy": "Ice Rupture DPS that hits harder below 50% HP. Ether Veil helps her use her ultimate more often.",
    "Dialyn": "Physical stunner who boosts Attack and Rupture damage. Often used as the support for Ye Shunguang and for Yixuan with Lucia. Her chain attack can lead into her ultimate.",
    "Banyue": "Fire Rupture DPS that builds Wrathful Fires to enter Visage of Wrath.",
    "Ye Shunguang": "Honed Edge attacker, strong during her Enlightened Mind state, with innate CRIT Rate. Performs best with Sunna or Dialyn, and her output drops without one of them. Zhao also appears on her teams.",
    "Zhao": "Ice Defense/Support with ATK and DMG buffs via Ether Veil, and healing from her Special Attack. Used on Ye Shunguang teams alongside Sunna.",
    "Sunna": "Physical Support seen in top teams with Ye Shunguang, and with Aria and Nangong Yu. UNVERIFIED: detailed kit not confirmed from the sources used.",
    "Aria": "Ether Anomaly. Appears in a top team with Nangong Yu and Sunna, and as a partner option for Remielle and Velina. UNVERIFIED: detailed kit not confirmed.",
    "Nangong Yu": "Ether Stun. Appears in a top team with Aria and Sunna. UNVERIFIED: detailed kit not confirmed.",
    "Cissia": "UNVERIFIED: Electric Attack agent rated S-tier. Role and synergy details not confirmed from the sources used.",
    "Promeia": "UNVERIFIED: Ice Anomaly agent rated S-tier. Role and synergy details not confirmed from the sources used.",
    "Starlight - Billy Kid": "UNVERIFIED: Physical Rupture agent rated S-tier, a separate unit from Billy Kid. Role and synergy details not confirmed.",
    "Pyrois": "UNVERIFIED: free story agent (I-Rank), Ether Attack. Role and synergy details not confirmed.",
    "Velina Airgid": "Wind Anomaly agent described as both sub-DPS and support. Anomaly pair with Remielle. Phoenix's best teams depend on her.",
    "Norma Hollowell": "Fire Stun agent. Part of a top team with Claret Flint and Rina. UNVERIFIED: detailed kit not confirmed.",
    "Remielle Dan": "Lumiflux Anomaly agent, the first of her attribute. Anomaly pair with Velina and part of the top Phoenix team. Very high usage in Shiyu Defense.",
    "Sigrid de L'Azur": "UNVERIFIED: Ice Attack agent rated highly in some trackers but with low usage. Role and synergy details not confirmed.",
    "Claret Flint": "Electric agent of the new Armorer specialty (Armorer W-Engines scale off Base DEF). Part of a top team with Rina and Norma. UNVERIFIED: detailed kit not confirmed.",
    "Roxy Ifrita Pryce": "UNVERIFIED: Wind Stun agent rated S-tier. Role and synergy details not confirmed from the sources used.",
    "Phoenix Reffaella": "Fire Anomaly carry. Her passive lets Anomaly DMG crit. Best team is with Remielle and Velina, and Velina is in nearly all strong Phoenix teams.",
    "Severian Lowell": "UNVERIFIED: Wind Attack agent, newly released. His full kit was not confirmed in the sources used.",
}


def build_rows():
    rows = []
    for name, rarity, attribute, specialty, faction in ROSTER:
        rows.append(
            {
                "name": name,
                "rarity": rarity,
                "attribute": attribute,
                "specialty": specialty,
                "faction": faction,
                # Simple derived tags. Add hand-picked tags (buffer, shield,
                # disorder, etc.) here if you want the chatbot to reason on them.
                "tags": [specialty.lower(), attribute.lower().replace(" ", "_")],
                # Re-running the script overwrites `notes` and `tags` with the
                # values in this file, so edit them here, not in the dashboard.
                "notes": NOTES.get(name),
            }
        )
    return rows


if __name__ == "__main__":
    from dotenv import load_dotenv
    from supabase import create_client

    load_dotenv()
    supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

    rows = build_rows()
    res = supabase.table("characters").upsert(rows, on_conflict="name").execute()
    print(f"Upserted {len(res.data)} agents")
    returned = {r["name"] for r in res.data}
    missing = [r["name"] for r in rows if r["name"] not in returned]
    print("Missing from response:", missing)