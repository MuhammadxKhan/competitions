# Strategy Notes

## Round 5 — Cross-sectional Relative Value

### Calibration

For each product family, the strategy calculates an equal-weighted
reference from the five constituent mid-prices.

The instrument-specific offset can be estimated as

```math
\hat{\alpha}_{i,d}
=
\frac{1}{T_d}
\sum_{t=1}^{T_d}
(P_{i,t}-M_{g,t})
```


Offsets are centred within each family:

```math
\sum_{i \in g}\alpha_i=0
```

Consequently, the residuals also sum to zero within each family.
This is a property of the pricing model, not a guarantee of
position or market neutrality.

### Data


| Day | Price observations | Trade records | Median spread |
|---|---:|---:|---:|
| 2 | 500,000 | 11,090 | 11 |
| 3 | 500,000 | 12,320 | 11 |
| 4 | 500,000 | 11,975 | 11 |


### Offset Stability

| Calibration comparison | Mean absolute difference |
|---|---:|
| Day 2 and Day 3 | 621.81 |
| Day 3 and Day 4 | 656.82 |
| Day 2 and Day 4 | 1,011.65 |

The relative-price relationships are not constant across the supplied days.

Median lag-one autocorrelation is approximately 0.9995 across the daily
samples, indicating substantial short-term persistence.

The submitted fair-value offsets match the Day 4 mean relative prices. 
Evaluating these offsets on Day 4 is therefore
an in-sample calibration diagnostic.

The prior-day experiments exclude future observations from offset
estimation. However, the submitted thresholds and instrument selection
are retained, so these experiments do not constitute fully
out-of-sample strategy evaluations.

All replay results represent simulated execution.


### Execution Model

The original strategy targets long or short positions of ten units and
retains existing inventory inside the threshold band.

The retrospective replay consumes displayed liquidity at each snapshot,
from the best price to deeper available order-book levels.

Cash and inventory are tracked separately. Marked-to-market portfolio
value is calculated as

```math
V_t=B_t+\sum_i q_{i,t}P_{i,t}
```

Execution cost relative to the contemporaneous mid-price is measured as

```math
C_{\mathrm{exec}}
=
\sum_k x_k(p_k-m_k)
```

where $x_k$ is the signed executed quantity, $p_k$ is the execution price
and $m_k$ is the mid-price immediately before execution.

The replay assumes immediate execution against displayed liquidity.
It does not model latency, competitor interaction, market impact or
order-book responses to previous orders.

Each day begins with zero cash and inventory. Terminal inventory is
marked to the final mid-price rather than forcibly liquidated.

### Replay Results

| Day | Model | Marked PnL | Maximum drawdown |
|---|---|---:|---:|
| 3 | Previous-day offsets | 9,760 | 72,418 |
| 4 | Submitted offsets | 542,520 | 40,450 |
| 4 | Previous-day offsets | -15,176 | 74,326 |
| 4 | Previous-day offsets, protected execution | -15,235 | 74,385 |
| 4 | Pooled prior-day offsets | -28,247 | 93,028 |

Protected execution restricts purchases to prices at or below the
estimated fair value and sales to prices at or above it.

This modification did not improve the tested outcome. Avoiding
individual unfavourable fills does not necessarily improve total
portfolio performance.

The comparison indicates substantial sensitivity to offset calibration.

### Risk and Limitations

Individual position limits do not control aggregate family exposure.

Other limitations include binary position targets, fixed thresholds,
static calibration and the absence of explicit execution-price protection
in the original submission.

The research considers calibration stability and execution behaviour
without modifying the historical competition implementation.

## Round 4 — Voucher Trading and Market Making

### Underlying Reference

The underlying reference combines a static anchor with fast and slow
exponential moving averages.

The static anchor provides stability but creates exposure to changes
in the underlying price regime.

### Voucher Trading

Voucher time value is measured as the difference between the voucher
mid-price and its intrinsic value.

Short positions are established using instrument-specific time-value
thresholds. Directional short exposure is also introduced when the
underlying exceeds its estimated reference by a sufficient amount.

The strategy does not calculate option Greeks, implied volatility or
a theoretical option price. Voucher positions are not systematically
delta-hedged.

### Hydrogel Market Making

Hydrogel uses an exponential moving-average reference adjusted by
current inventory.

Positive inventory reduces the quoting reference, encouraging inventory
reduction. Negative inventory raises it.

Quotes are constrained by the visible market, position limits and
maximum quote size.

### State and Execution

The underlying moving averages and deep-voucher state are stored as
attributes of the Trader instance.

Their persistence depends on the lifecycle of the competition runtime.
They are not explicitly serialized through traderData.

The original competition submission is preserved unchanged.
