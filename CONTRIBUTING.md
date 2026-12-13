# Contributing to InventPro

Thank you for your interest in contributing to **InventPro**!

## Development Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/Gokul-Vinayagam/inventpro.git
   cd inventpro
   ```
2. Create a virtual environment and install development dependencies:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux / macOS:
   source venv/bin/activate

   pip install -r requirements-dev.txt
   ```
3. Run the application locally:
   ```bash
   python app.py
   ```
4. Before opening a pull request, run linting and tests:
   ```bash
   ruff check .
   pytest -v
   ```

## Guidelines

- **Offline-first rule**: Do not introduce external CDN URLs into templates. All frontend libraries belong under `static/vendor/`.
- **Per-user isolation**: Every database query on user-owned models (`Product`, `Bill`, `BillItem`, `Customer`, `Supplier`, `ProductColumn`, `RestockReminder`, `BorrowTransaction`, `Payment`) must filter by `user_id == current_user.id`.
- **Keep changes focused**: Follow existing blueprint patterns in `routes/` and add tests in `tests/` for new behavior or bug fixes.
- **Commit style**: Use clear [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `build:`, `ci:`).

## Reporting Bugs & Requesting Features

Please use the GitHub [issue templates](.github/ISSUE_TEMPLATE/) so maintainers have reproducible details.
