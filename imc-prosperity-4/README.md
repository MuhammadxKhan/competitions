# IMC Prosperity 4 — Relative-Value Trading

**Competition:** IMC Prosperity 4, Round 5  
**Result:** Top 15 globally out of 22,000+ teams *(verify against official results)*  
**Language:** Python

## Overview

A cross-sectional relative-value trading strategy developed for IMC Prosperity 4.

The strategy operates across ten product families, each containing five related instruments. Rather than forecasting each instrument independently, it estimates a family-level reference price and applies static instrument-specific adjustments to identify relative price deviations.

Positions are established when these deviations exceed product-specific entry thresholds.

## Strategy

For instrument \(i\) in family \(g\), the reference price is:

\[
M_{g,t}=\frac{1}{5}\sum_{j\in g}P_{j,t}
\]

\[
FV_{i,t}=M_{g,t}+\alpha_i
\]

\[
r_{i,t}=P_{i,t}-FV_{i,t}
\]

where:

- \(P_{i,t}\) is the instrument mid-price
- \(M_{g,t}\) is the equal-weighted family mid-price
- \(\alpha_i\) is a static instrument-specific offset
- \(r_{i,t}\) is the relative-value residual

The strategy targets short positions when residuals exceed positive thresholds and long positions when they fall below negative thresholds.

Positions are constrained to \(\pm 10\) units per instrument. Existing inventory is retained while the signal remains inside its entry threshold.

## Implementation

- 10 product families and 50 instruments
- 50 static fair-value offsets
- 44 actively traded instruments
- Product-specific residual entry thresholds
- Family-level order-book validation
- Position-target execution against visible liquidity

The offsets are centred within each family, preserving the equal-weighted family reference as the average adjusted fair value.

## Research

Supporting research uses the supplied Round 5 order-book data to investigate:

- Family-level price relationships
- Residual distributions and stability
- Calibration and threshold sensitivity
- Alternative reference-price construction
- Execution costs and visible liquidity
- Inventory sizing and exit policies

Alternative implementations are evaluated separately from the original competition submission.

## Limitations

The strategy relies on sufficiently stable cross-sectional relationships and static instrument-specific offsets.

Its binary position-targeting mechanism does not continuously scale exposure with signal strength. Execution consumes visible liquidity without an explicit fair-value-based price boundary, meaning theoretical signal edge may not survive execution.

The supplied market data does not provide participant-level trade attribution or usable strategy PnL. Consequently, offline execution experiments should not be interpreted as historical realised performance.

## Repository Structure

- `src/trader.py` — Original competition implementation.
- `docs/strategy_notes.md` — Methodology, calibration assumptions and limitations.
- `research/round5_analysis.ipynb` — Supporting quantitative analysis.
- `tests/test_trader.py` — Strategy invariants and implementation tests.
- 
<img width="806" height="468" alt="image" src="https://github.com/user-attachments/assets/bd931e99-6a23-494d-99cc-7ac9c5f30f3e" />

