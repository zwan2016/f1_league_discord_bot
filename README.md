# F1 25 League Discord Bot

Telemetry recording for F1 25 and the 2026 Season Pack, with automatic post-race MP4 generation.

---

## For Recorders: Quick Start

> The recorder runs this program during the race, then uploads the generated file to Discord after the race ends.

### Option 1: Download the exe directly (recommended — no software installation required)

1. Go to the [Releases](../../releases) page and download the latest `F1_Recorder.exe`
2. Double-click to run it and follow the on-screen instructions to configure UDP in F1 25
3. Start the race and keep the program running in the background
4. After the race, press `Ctrl+C` — the program automatically generates `race.zip` in the same directory
5. Upload `race.zip` to the designated Discord channel

**About security**: This exe is automatically built by GitHub Actions from this repository's source code. The build process is fully transparent — visit the [Actions](../../actions) page to view detailed logs for every build. The downloaded file corresponds directly to the source code.

### Option 2: Run with Python directly

```bash
git clone https://github.com/zwan2016/f1_league_discord_bot.git
cd f1_league_discord_bot
pip install -r requirements.txt
python -m udp_capture.capture --db data/race.db
```

### F1 25 In-Game Settings

Go to `Settings → Telemetry Settings` and configure as follows:

| Option | Value |
|--------|-------|
| UDP Telemetry | On |
| UDP Format | 2026 for the Season Pack, or 2025 for the base game / compatibility output |
| UDP IP Address | `127.0.0.1` (same PC as game) or recorder's LAN IP |
| UDP Port | `20777` (default) or the port you entered at startup |
| UDP Send Rate | 20Hz (recommended) |

### 2026 Season Pack compatibility

The recorder automatically selects the parser from the packet's `packet_format`
(2025 or 2026), rather than `game_year`. Native 2026 supports up to 24 cars and
16-bit driver/network/team IDs. Existing 2025 recordings remain supported.
The animation recognizes the eleven 2026 teams (including Audi and Cadillac)
under both native IDs 476–486 and compatibility IDs 220–230. Legacy Sauber
remains Sauber; it is not globally renamed to Audi. Madrid / MADRING (track 42)
uses the Spanish flag; reverse layouts 39–41 are also recognized.

Both the **bot and recorder must be updated**. An existing downloaded exe does
not acquire these changes until rebuilt and released. FFmpeg must be on PATH
on the bot server. The Python dependency stays on `f1-packets` 2025; the 2026
parser is bundled separately because both library releases occupy `f1.packets`.

Parser reference: [f1-packets 2026.1.1](https://pypi.org/project/f1-packets/2026.1.1/).
Protocol reference: [EA UDP specification](https://forums.ea.com/blog/f1-games-game-info-hub-en/ea-sports%E2%84%A2-f1%C2%AE25-udp-specification/12187347).

Run regression tests with `python -m unittest discover -s tests -v`.
Fixtures cover both wire formats and 24-car recording; an in-game DLC recording
is still needed to validate behavior against the installed game patch.

---

## For Developers: Project Structure

```
├── recorder_app.py              # Windows exe entry point, includes in-game setup guide
├── requirements.txt
├── .env.example                 # Bot environment variable template
├── build/
│   └── recorder.spec            # PyInstaller build config
├── .github/workflows/
│   └── build-recorder.yml       # GitHub Actions auto-build and release
├── udp_capture/                 # Telemetry capture
│   ├── capture.py               # UDP listener, saves zip on Ctrl+C
│   ├── recorder.py              # SQLite writer, handles Flashback rewind
│   ├── packets.py               # Selects 2025 / 2026 parser by wire format
│   └── vendor/                  # MIT-licensed f1-packets 2026.1.1 parser
├── bot/                         # Discord Bot
│   ├── main.py                  # Bot entry point
│   ├── cogs/race.py             # Receive file upload → parse → send embed + MP4
│   └── utils/db.py              # Async SQLite query utilities
└── visualizer/
    └── race_animation.py        # Pillow renderer + FFmpeg MP4 encoder
```

### Build exe locally

```bash
pip install pyinstaller
pyinstaller build/recorder.spec
# Output: dist/F1_Recorder.exe
```

### Run the Bot locally

```bash
echo "your-discord-token" > config/discord_token
python3 -m bot.main
```

### Deploy the Bot to a Server (Oracle Cloud Free Tier recommended)

**1. Create a VM**

In the OCI Console, go to **Compute → Instances → Create Instance**:
- Shape: `VM.Standard.A1.Flex` (ARM, Always Free) — 2 OCPUs, 12 GB RAM
- OS: Ubuntu 22.04
- Make sure to assign a public IP and download the SSH private key

**2. SSH into the VM**

```bash
chmod 400 ~/Downloads/your-key.key
ssh -i ~/Downloads/your-key.key ubuntu@<public-ip>
```

**3. Install dependencies**

```bash
sudo apt update && sudo apt install -y python3-pip python3-venv ffmpeg git
```

**4. Clone and set up**

```bash
git clone https://github.com/zwan2016/f1_league_discord_bot.git
cd f1_league_discord_bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**5. Configure**

```bash
echo "your-discord-token" > config/discord_token
# Optionally restrict upload permission by Discord role:
echo "League Member" > config/roles
```

> Channel restrictions are managed in Discord itself: **Server Settings → Integrations → your bot → Manage**. No code config needed.

**6. Test run**

```bash
python3 -m bot.main
# Should print: [bot] Logged in as ...
# Ctrl+C to stop
```

**7. Set up systemd for auto-start and crash recovery**

```bash
sudo nano /etc/systemd/system/f1bot.service
```

Paste:

```ini
[Unit]
Description=F1 League Discord Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/f1_league_discord_bot
ExecStart=/home/ubuntu/f1_league_discord_bot/.venv/bin/python3 -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable f1bot
sudo systemctl start f1bot
sudo systemctl status f1bot
```

**Useful commands**

```bash
journalctl -u f1bot -f          # live logs
sudo systemctl restart f1bot    # restart after git pull
```

**Updating the bot**

```bash
cd ~/f1_league_discord_bot && git pull && sudo systemctl restart f1bot
```

---

## Publishing a New Release

```bash
git tag v1.0.0
git push --tags
```

GitHub Actions automatically builds the exe in a Windows environment and creates a Release with the file ready to download.
