# TraceBack AI — The Lost & Found Detective

TraceBack AI is a campus lost-and-found platform designed to connect people who have lost an item with people who have found one. Instead of relying on scattered messages, notice boards, or group chats, the platform brings reports together and helps identify potential matches.

> **Project Status:** Hackathon prototype in development. Features depend on the backend and deployment configuration.

## The Problem

On campuses, lost belongings are often reported through scattered chats, notice boards, or word of mouth. People who find items may not know their owners, while owners may not know where to search.

TraceBack AI aims to make this process more organised, intelligent, and secure.

## Our Solution

TraceBack AI provides a shared lost-and-found workflow:

1. Users submit lost-item or found-item reports.
2. Reports include item details, category, brand, colour, description, time, location, and optional images.
3. The matching workflow identifies potential lost-and-found pairs.
4. Candidate matches display scores and supporting signals.
5. Ownership can be checked using private verification questions.
6. A recovery pass supports the final handover process.

## Key Features

- **Detective Hub:** Dashboard showing reports, matches, and activity metrics.
- **Lost & Found Reporting:** Submit reports with item descriptions, photos, timestamps, and locations.
- **AI Matching:** Review potential matches using image, text, location, and time signals.
- **Ownership Verification:** Verify ownership through private clues and answers.
- **Recovery Workflow:** Use a recovery code to confirm item handover.
- **Campus Map:** View item locations and candidate match connections.
- **Agentic Workflow:** Inspect workflow stages and activity logs.
- **Notifications:** Receive and manage application alerts.
- **Demo Mode:** Run the detective demonstration and reset demo data.

## Matching Signals

The application displays four matching signals:

- Image Similarity
- Text Similarity
- Location Score
- Timestamp Score

These signals contribute to an overall match score and explanation. A suggested match is not proof of ownership and should be verified before an item is returned.

## Technology Stack

### Frontend
- React 18
- TypeScript
- Vite
- Tailwind CSS
- Leaflet
- Recharts
- Lucide React

### Project Structure

```text
TraceBack/
└── lost-found-detective/
    ├── frontend/
    │   ├── index.html
    │   ├── package.json
    │   ├── vite.config.ts
    │   └── src/
    │       ├── App.tsx
    │       ├── main.tsx
    │       ├── index.css
    │       ├── types.ts
    │       └── components/
    │           └── DetectiveMap.tsx
    ├── backend/
    ├── database/
    ├── docs/
    └── tests/
```

The frontend communicates with API routes under `/api`. During local development, Vite proxies `/api` and `/uploads` requests to `http://127.0.0.1:8000`.

## Run Locally

Requirements:
- Node.js
- npm

```bash
cd lost-found-detective/frontend
npm install
npm run dev
```

Vite will display the local development URL in your terminal.

### Production Build

```bash
npm run build
```

The production files are generated in the `dist/` directory.

The backend must be started separately for API-backed features to work.

## Deployment on Vercel

The frontend is a Vite application inside a subdirectory.

Use these Vercel settings:

| Setting | Value |
|---|---|
| Framework | Vite |
| Root Directory | `lost-found-detective/frontend` |
| Install Command | `npm install` |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| Node.js Version | 22.x |

**Important:** Vercel frontend deployment does not automatically deploy the backend, database, or image storage.

The local Vite proxy does not run in production. A separately hosted backend needs an appropriate API routing or public API URL configuration, along with suitable CORS settings.

## Hackathon Demo Walkthrough

1. Open the Detective Hub.
2. Submit or review a lost/found report.
3. Open AI Matches and explain the matching signals.
4. Demonstrate ownership verification.
5. Show the recovery-code workflow.
6. Explore the Campus Map.
7. Show notifications and workflow activity.
8. Demonstrate the reset option using demo data.

## Responsible Use and Limitations

- A suggested match is not confirmation that two reports refer to the same item.
- Ownership should be verified before returning an item.
- Private verification answers and personal contact details should not be exposed publicly.
- Real institutional use requires appropriate authentication, authorization, secure storage, backups, privacy controls, and abuse prevention.
- Do not claim autonomous AI capabilities or model accuracy unless they are actually implemented and validated.

## Future Scope

- Improved multimodal matching.
- Real-time notifications.
- Secure student and administrator accounts.
- QR-based recovery verification.
- Integration with campus identity systems.
- Analytics for campus lost-and-found activity.

## Contributing

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Submit a pull request with a clear description.

## License

No license has been specified yet. All rights remain with the repository owner unless a license is added.
