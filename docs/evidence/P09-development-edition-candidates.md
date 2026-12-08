# P09 development edition candidates — engineering evidence only

Built from `main` commit `bbfb6f13f20eff50752eef48a76c082a98b9c838` with the existing `packaging/build_edition.py` on 2026-12-09. Five archives were generated outside the repository. For each archive, local verification checked ZIP CRC, manifest edition/status, matching edition policy, file inventory count and absence of paths containing private-key, issuer-private, customer-license or owner-tools markers.

| Edition | Archive | Bytes | SHA-256 | Files |
|---|---|---:|---|---:|
| Community | `SnowRealm-Community-v0.2-DEVELOPMENT.zip` | 293242 | `6abfb656ef8d1b6cc087355995991359a10e379da957ec7b3244d268cde20477` | 85 |
| Creator | `SnowRealm-Creator-v0.2-DEVELOPMENT.zip` | 293307 | `427c972096ac38f2ecd09757078de2b718227fc900e8836919cbcafc9b825285` | 85 |
| Professional | `SnowRealm-Professional-v0.2-DEVELOPMENT.zip` | 293348 | `708988f486a3c301f503365411ab618fdea836e58c821ff8bac4d1c966e0f05f` | 85 |
| Studio | `SnowRealm-Studio-v0.2-DEVELOPMENT.zip` | 293355 | `38ee26fb59944501742c77140ebee70584e782dffdd31af48009df8055d32587` | 85 |
| Enterprise | `SnowRealm-Enterprise-v0.2-DEVELOPMENT.zip` | 293376 | `b6deba94f593be2495e42eced6eed8f54d7a91a904a43e84f2852c0709abcbd6` | 85 |

Every package manifest declares `status=DEVELOPMENT`, `release_authorized=false`, and no issuer key fingerprint. No license or paid assets are included. This proves only successful generation and archive integrity. It is not the five-edition `v1.0.0` release-candidate set; no actual license was issued, no buyer entitlement was delivered, and no legal rights or owner approval was established. P09-T006 and P09-T012 remain open.
