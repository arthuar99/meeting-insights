(Tailwind notes)

This project now includes the Tailwind CDN for rapid prototyping. To migrate templates to Tailwind:

- Replace custom layout classes (e.g., `.container`, `.navbar`, `.card`) with Tailwind utilities like `max-w-7xl mx-auto px-4`, `bg-slate-800`, `rounded-xl`, `shadow-lg`.
- Use the configured color names via Tailwind (accent-teal, accent-cyan, accent-purple) in utility classes, e.g. `text-accent-teal` or `bg-accent-cyan`.
- Keep `static/style.css` for component-level styles and overrides; gradually move rules into templates as utility classes when convenient.

If you prefer a production-ready Tailwind build (recommended for performance), remove the CDN and set up a PostCSS/ Tailwind CLI build step to generate a minimized CSS file.

## Docker Quickstart

Run the app with Docker Compose (builds image, starts Postgres, runs migrations, and serves the app):

1. Copy `.env.example` to `.env` and edit values as needed.
2. Build and start:

   docker compose up --build

The API will be available at http://localhost:8000 and a health endpoint at http://localhost:8000/health

## Documentation

See the `docs/` directory for more information:

- `docs/INSTALLATION.md` - installation and Docker instructions
- `docs/DEVELOPMENT.md` - development workflow and running tests
- `docs/CI.md` - CI workflow details
- `CONTRIBUTING.md` - how to contribute
