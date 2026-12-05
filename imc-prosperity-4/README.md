# IMC Prosperity 4 — Algorithmic Trading

**Competition result:** Top 15 globally — IMC Prosperity 4.

Python trading strategies developed for IMC Prosperity 4, covering voucher
trading, inventory-aware market making and cross-sectional relative value.

The repository preserves the original Round 4 and Round 5 competition
implementations alongside retrospective quantitative research and strategy tests.

## Strategies

| Round | Approach | Implementation |
|---|---|---|
| 4 | Voucher time-value trading, directional signals and market making | [r4.py](src/r4.py) |
| 5 | Cross-sectional relative value across related products | [r5.py](src/r5.py) |
<img width="806" height="468" alt="image" src="https://github.com/user-attachments/assets/bd931e99-6a23-494d-99cc-7ac9c5f30f3e" />

## Round 5 — Relative Value

The strategy operates across ten product families, each containing five
related instruments. Rather than forecasting every instrument independently,
it estimates a family-level reference price and applies instrument-specific
offsets to identify relative price deviations.

For instrument $i$ in family $g$, the family reference is

```math
M_{g,t} = \frac{1}{5}\sum_{j \in g} P_{j,t}
```

The estimated fair value and residual are

```math
FV_{i,t} = M_{g,t} + \alpha_i
```

```math
r_{i,t} = P_{i,t} - FV_{i,t}
```

where $P_{i,t}$ is the instrument mid-price and $\alpha_i$ is a static
instrument-specific offset.

Positions are determined by product-specific thresholds:

```math
q_{i,t}^{*} =
\begin{cases}
-10, & r_{i,t} > h_i \\
+10, & r_{i,t} < -h_i \\
q_{i,t}, & \lvert r_{i,t}\rvert \leq h_i
\end{cases}
```

The implementation retains existing inventory inside the threshold band
and executes towards the desired position against visible order-book liquidity.

### Implementation

- 50 instruments across 10 product families.
- 44 actively traded instruments.
- Static, family-centred fair-value offsets.
- Product-specific entry thresholds.
- Family-level order-book validation.
- Liquidity-constrained execution.
- Position limits of 10 units per instrument.


## Round 4 — Voucher Trading and Market Making

The Round 4 strategy combines an underlying price reference, voucher
time-value signals and inventory-adjusted market making.

The underlying reference is

```math
FV_t = 0.65(5249) + 0.10EMA_{50,t} + 0.25EMA_{500,t}
```

Voucher time value is estimated as

```math
TV_t = C_t - \max(S_t-K,0)
```

For Hydrogel, the market-making reference is adjusted according to inventory:

```math
FV_t^{adj} = EMA_{250,t} - 0.07q_t
```

The implementation applies instrument-specific position limits and
liquidity-constrained execution.


## Validation

Supporting research examines:

- Reconstruction and stability of relative-price offsets.
- Chronological calibration.
- Residual persistence.
- Execution costs and visible liquidity.
- Inventory and family-level exposure.

Regression tests cover position limits, order-book execution,
signal behaviour, calibration invariants and inventory-aware quoting.

The original competition implementations are unchanged.


## Limitations

- Relative-price relationships may change between trading regimes.
- Fixed offsets and thresholds can become stale.
- Centre-weighted residuals do not guarantee portfolio neutrality.
- Round 5 position sizing does not scale with signal strength.
- Round 4 voucher exposure is not explicitly hedged using option Greeks.
- Snapshot execution cannot reproduce the competition matching engine.

See [Strategy Notes](docs/strategy_notes.md) for the methodology and
additional discussion.





