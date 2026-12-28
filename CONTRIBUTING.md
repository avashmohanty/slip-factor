# Contributing to slip-factor

Thanks for taking a look. Small, focused pull requests are easiest to review.

1. Fork the repo and create a branch from `main`.
2. Keep it standard-library Python 3 (3.9+). No new dependencies, please.
3. Add or update a test in `tests/` for any behaviour change, then run:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. Use synthetic data only. Never commit real project, client, employer or
   personal names, even in an issue.
5. Open a pull request that says what problem it solves and how you checked it.

Bug reports and ideas are welcome as GitHub issues. An export sample (sanitized)
that reproduces the problem helps a lot.
