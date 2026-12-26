# CHHAYA — Character, Kingdom Guardian & NPC Production Bible (Style B)

**Locked Visual Style:** **Style B — Epic Mythological 3D Feature** (UE5 / *Mahavatar Narsimha* heroic proportions, bronze/gold PBR, carved ancient Indian temple motifs, volumetric lighting — **zero chibi**, **zero western orc/Greek titan**, **zero Google Flow**).

---

## 1. Full Cast Inventory (13 Stylized Game + Movie Characters)

### A. Heroes & Core Mythic Cast (5)
| Slug | Role | Height | Kingdom / Setting | `.glb` Status |
| :--- | :--- | :---: | :--- | :--- |
| **`arin`** | Protagonist | `1.78 m` | Modern India → All 5 Kingdoms | Built on Colab (`3.90 MB`, `48k` tris, 2K UV). **Pending Drive pull → `assets/characters/heroes/arin.glb`.** |
| **`maya`** | Deuteragonist | `1.72 m` | Modern India → All 5 Kingdoms | Built on Colab (`4.06 MB`, `48k` tris, 2K UV). **Pending Drive pull.** |
| **`devan`** | Missing Friend / Echo | `1.80 m` | Letter / Jalmandal Echo / Akashlok | Built on Colab (`4.10 MB`, `48k` tris, 2K UV). **Pending Drive pull.** |
| **`ferryman`** | River Boatman NPC | `1.74 m` | Twilight River Ghat | Built on Colab (`4.30 MB`, `48k` tris, 2K UV). **Pending Drive pull.** |
| **`krishna`** | Divine Witness | `1.92 m` | Akashlok (Ether Void) | Built on Colab (`4.40 MB`, `48k` tris, 2K UV; replaces chibi `krishna_3.glb`). **Pending Drive pull.** |

### B. Kingdom Guardians & Avatars (5 — Replacing Generic Legacy Assets)
| Slug | Kingdom | Replaces | Design Language | Height | PBR Preset |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`agnikund_guardian`** | **Agnikund** (Fire) | `cronos_titan` | Volcanic black basalt + antique copper kshatriya armor + molten orange fissures + horned mukut | `2.45 m` | `agnikund_basalt_magma` |
| **`dharagarh_guardian`** | **Dharagarh** (Earth) | `monster_orc` | Weathered ochre sandstone + temple bronze Dvarapala/Yaksha + moss crevices + glowing amber runes | `2.45 m` | `dharagarh_sandstone_moss` |
| **`jalmandal_avatar`** | **Jalmandal** (Water / *Jalmahal*) | *(New!)* | Deep indigo-teal aquatic deity avatar + oxidized verdigris brass + pearl-fin mukut + cyan runes | `2.10 m` | `jalmandal_wet_slate_cyan` |
| **`vayushikhar_guardian`** | **Vayushikhar** (Air) | *(New!)* | Himalayan pale moonstone + brushed antique silver + cloud-scroll pauldrons + ice-blue seams | `2.45 m` | `vayushikhar_moonstone_silver` |
| **`akashlok_sentinel`** | **Akashlok** (Ether) | *(New!)* | Obsidian-violet polished slate + antique 3000K gold mandala inlays + fused collar-arc | `2.45 m` | `akashlok_obsidian_gold` |

### C. Grounded Indian NPCs (3)
| Slug | Role | Locations | Visual Design |
| :--- | :--- | :--- | :--- |
| **`archivist_npc`** | Elder Researcher (GDD Major NPC) | Pune / Library / Dharagarh | Late-60s Indian scholar, silver mustache, brass spectacles, indigo Nehru waistcoat, kurta, tulsi bracelet |
| **`temple_priest_npc`** | Pujari / Caretaker | Shaniwar Wada / Dharagarh | Saffron angavastram, cream dhoti, rudraksha mala, janeu, vibhuti/kumkum tilak |
| **`heritage_guide_npc`** | Local Witness / Guide | Living world crowds / Jalmandal echoes | Late-20s Indian woman, deep-teal kurti, slate dupatta, flat sandals, subtle bindi |

---

## 2. Standard 54-Bone Humanoid Rig (Mixamo / Godot 4 / Unity 6)
- **Root / Torso:** `Hips` → `Spine` → `Spine1` → `Spine2` → `Neck` → `Head`
- **Face Micro-Bones:** `Jaw`, `Eye_L`, `Eye_R`
- **Arms (L/R):** `Shoulder` → `UpperArm` → `LowerArm` → `Hand` → `Thumb`, `Index`, `Fingers`
- **Legs (L/R):** `UpperLeg` → `LowerLeg` → `Foot` → `ToeBase`
- **GPU Skinning Contract:** Max **4 bone influences per vertex**, normalized sum = `1.0`, zero orphan vertices.

## 3. Facial Expression Shape Keys (14)
`blink_L`, `blink_R`, `brow_up`, `brow_down`, `brow_sad`, `smile`, `frown`, `scowl_anger`, `fear_wide`, `shock_open`, `smirk_L`, `smirk_R`, `jaw_open`, `cheek_puff`

## 4. Indic Parler-TTS Hindi Lip-Sync Visemes (14)
`vis_sil`, `vis_AA`, `vis_E`, `vis_I`, `vis_O`, `vis_U`, `vis_MBP`, `vis_FV`, `vis_L`, `vis_TH`, `vis_CH`, `vis_SS`, `vis_RR`, `vis_NN`

## 5. Baked NLA Interaction & Guardian Animations (12)
- **All Cast:** `Idle_Breathe`, `Walk`, `Run`, `Talk_Gesture`, `Turn_Head_Look`
- **Heroes / NPCs / Deities:** `Inspect_Artifact`, `PickUp_Low`, `Torch_Hold`, `Push_Gate`
- **Guardians / Avatars / Deities:** `Guardian_Awaken`, `Guardian_Stomp`, `Guardian_Cast`

## 6. PBR Color-Space Contract (Blender, Godot 4, Unity 6, Three.js)
- **Base Color (`albedo`)** & **Emissive (`emissive`)** → **`sRGB`**
- **Normal (`normal`, OpenGL +Y)**, **Height**, **Roughness**, **AO**, **Metallic**, **ORM (`R=AO, G=Roughness, B=Metallic`)** → **`Non-Color` / Linear**
