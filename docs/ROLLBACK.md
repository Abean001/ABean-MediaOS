# Rollback to LibreELEC

ABean MediaOS runs on a **different SD card** than LibreELEC. Rollback does not require uninstall scripts.

## Steps

1. Shut down the Raspberry Pi cleanly if the UI is reachable (**Settings → Shutdown** when available), or hold the power button / unplug after halt.
2. Remove the ABean MediaOS microSD card.
3. Insert your original LibreELEC microSD card.
4. Power on. LibreELEC boots exactly as before.

## Keep the MediaOS card

Store the MediaOS card labeled. You can reinsert it later without affecting LibreELEC.

## If you installed MediaOS tools onto the wrong card by mistake

This project’s installer targets the **currently booted** OS only. It cannot erase a card that is not inserted. If you accidentally ran the installer on a card you care about:

- Restore that card from your own backup image, or
- Re-flash Raspberry Pi OS / LibreELEC from official images.

The MediaOS installer does not open public admin ports and does not modify network services on other machines (including your Jellyfin server).
