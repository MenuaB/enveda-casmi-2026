# One permitted correction-v1 refit

The original C checkpoint will first be replayed as an exposed diagnostic.
One refit is materially required afterwards: the original training feature
rows used the first cohort in each mixed-source group to choose reference
masks, and used a different mixed-polarity analogue aggregation than the
frozen deployed parent.  Both alter reference-dependent input features rather
than only the final ordering.  The correction retains the same feature schema,
XGBoost hyperparameters, deterministic training downscale, and one-fit limit.

Fresh development and confirmation identities were reserved before this refit;
the original development and confirmation identities are excluded as exposed.
