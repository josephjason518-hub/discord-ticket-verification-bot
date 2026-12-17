# discord-ticket-verification-bot
Production-ready Python Discord bot featuring persistent ticket panels, automated transcript logging, and role-based member verification.
# Discord Ticket & Verification Bot (`discord.py 2.x`)

A lightweight, persistent Discord bot engineered for gaming communities, studios, and service hubs. Built with `discord.py` and `SQLite3` to survive bot restarts without breaking interactive UI buttons.

## Key Features
- **Persistent UI Views (`timeout=None`):** Ticket creation, closing, and verification buttons remain active across restarts.
- **SQLite3 Ticket Tracking:** Automatically logs channel IDs, ticket owners, timestamps, and status (`OPEN` / `CLOSED`).
- **Automated HTML/TXT Transcripts:** Exports the last 200 messages upon ticket closure and archives them to `#ticket-logs`.
- **One-Click Role Verification:** Grants the `Verified` role instantly while preventing duplicate role assignments.

## Setup & Usage
1. Install dependencies:
   ```bash
   pip install discord.py
