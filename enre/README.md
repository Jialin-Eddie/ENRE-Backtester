# ENRE Bench v2

This release keeps forecasting models separate from evaluation, inspired by [Backtrader](https://github.com/mementum/backtrader). It does not depend on Backtrader. See [operator instructions](v2/DEPLOY.md).

Treat the 18 files in v2 as a frozen snapshot. Check out the approved full commit, then verify that git rev-parse HEAD:enre/v2 returns 6be51bd3f9e491fe95ad44c2526a4f65363b6272. Use a new directory and PR for protocol changes. Keep official data, submissions and evaluation records outside Git. Execute only on a trusted operator host.

## Optional tuning policy

Run from a clean operator checkout. Use a new output directory outside Git.

    python enre/tune.py /private/train.csv /private/experiment01 model1.py model2.py

This wrapper exports the pinned Git tree instead of running working-copy evaluator files. It pre-registers source hashes, runs only inner folds and stops after five consecutive trials without a relative MAE improvement above 0.5%, with at most 20 unique candidates per invocation. Its selection metric is zero-gap inner MAE, for point prediction experiments only. The other metrics remain in the reports. The wrapper does not change competition scoring or the SSH gateway.

Keep one registered budget across related experiments. The wrapper cannot enforce limits across new directories or accounts. The operator should approve a single frozen candidate for outer review and keep the final 12 weeks sealed. A Git snapshot identifies content, not who can edit the runner or authorize another evaluation.
