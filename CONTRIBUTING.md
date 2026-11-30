# Contributing to BrowserPilot

Thank you for considering a contribution. BrowserPilot is an open-source project for AI-assisted browser testing and workflow automation. Contributions from developers, QA engineers, documentation writers, and testers are welcome.

## Before you start

- Read the [README](README.md) and relevant documentation in `docs/`.
- Check existing [issues](https://github.com/Ghost-Coder23/BrowserPilot/issues) and pull requests before starting work.
- For a significant feature or architectural change, open an issue or discussion first so we can agree on the approach.
- The project is actively evolving. Ask before investing time in a large change.

## Development branch

The active development branch is `main`. The maintainer works directly on `main`; external contributors should work in their own forks and submit focused pull requests back to `main`.

1. Fork the repository.
2. Clone your fork.
3. Create a focused feature or fix branch in your fork from `main`.
4. Make your changes and add or update tests.
5. Run the relevant checks described in the backend, frontend, or engine documentation.
6. Push your branch to your fork and open a pull request targeting the upstream `main` branch.

Example:

```bash
git clone https://github.com/YOUR-USERNAME/BrowserPilot.git
cd BrowserPilot
git checkout main
git checkout -b feat/short-description
```

## Contribution guidelines

- Keep pull requests focused and reasonably small.
- Follow the existing code style and project structure.
- Add tests for bug fixes and behavior changes where practical.
- Update documentation when setup, configuration, behavior, or security assumptions change.
- Do not commit generated files, local databases, build output, private environment files, API keys, passwords, or customer data.
- Never weaken authentication, workspace isolation, credential protection, URL validation, or execution restrictions to make a test pass.
- Do not add arbitrary AI-generated shell, Python, or JavaScript execution to the browser worker.
- Explain security implications for changes that affect browser navigation, network access, credentials, or high-impact actions.

## Reporting bugs

Use the Bug report issue template. Include:
- A clear title and expected versus actual behavior.
- Reproduction steps and the affected component.
- Relevant sanitized logs and test output.
- Browser, operating system, and deployment details when relevant.

Remove API keys, cookies, authorization headers, passwords, personal information, private hostnames, and customer data before sharing logs or screenshots.

## Proposing features

Use the Feature request template. Describe the problem, the users affected, the proposed behavior, and any security or privacy implications.

## Pull requests

A good pull request includes:
- A concise explanation of the problem and solution.
- Linked issue, if one exists.
- Tests/checks performed and their results.
- Screenshots or recordings for meaningful UI changes, using synthetic data.
- Documentation updates where needed.

CI must pass before a change is considered for merge. Maintainers may request changes or additional tests.

## Security issues

Please do not report exploitable vulnerabilities in public issues. Do not publish exploit details, credentials, or sensitive target information. Contact the repository owner privately through the contact options on the [GitHub profile](https://github.com/Ghost-Coder23) and provide enough information to reproduce the issue safely.

## License

By contributing, you agree that your contributions are provided under the [MIT License](LICENSE).
