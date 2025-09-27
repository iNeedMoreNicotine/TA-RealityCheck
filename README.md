# TA-RealityCheck

This project implements and evaluates **technical analysis trading strategies** in the Taiwan stock market.  
It applies **White’s Reality Check (WRC, White 2000)** to address **data-snooping bias** and test whether excess returns from strategies are statistically significant.

This repository is a cleaned-up, reproducible version of my **Master’s thesis in Finance at National Taiwan University (陳柏言, 2023)**.
📄 [Read Thesis abstract](./ABSTRACT.md)
👉 [Full Thesis available at NTU Library](https://tdr.lib.ntu.edu.tw/jspui/handle/123456789/91210)

---

## Background

Technical analysis remains controversial under the **Efficient Market Hypothesis (EMH)**, which suggests that asset prices fully reflect available information.
However, prior literature (Brock et al., 1992; Lo et al., 2000; Hsu & Kuan, 2005) shows that some trading rules can outperform benchmarks in less efficient markets.  

Taiwan’s equity market exhibits **behavioral biases and inefficiencies** (e.g., disposition effect, speculative trading, superstitious price-setting), making it an ideal setting to re-examine technical analysis with robust statistical tools.  

---

## Methodology

- **White’s Reality Check (WRC)**  
  - A bootstrap-based test against data-snooping bias.  
  - Null hypothesis: No strategy significantly outperforms the benchmark.  
  - Benchmark: Zero-return (no position).  

- **Strategy Pool (801 total)**  
  - **289 crossover strategies** (e.g., MA cross, KD cross, RSI vs RSIMA).  
  - **512 filter-based strategies** (crossover + noise filters, e.g., Close > MA(20), RSI > RSIMA(20)).  
  - Indicators used: **MA, MAX/MIN, KD, MACD, RSI, RSIMA**.  
  - **Long-only rules** (short selling excluded due to Taiwan market constraints).  

- **Backtesting Setup**  
  - **Data source**: Yahoo Finance (daily OHLC prices).  
  - **Sample period**: 2016/01/01 – 2020/12/31 (in-sample).  
  - **Out-of-sample**: 2021/01/01 – 2022/12/31.  
  - **Universe**: Taiwan 50, High Dividend 50, and Mid-Cap 100 constituents.  
  - **Transaction costs**: Brokerage fee 0.1425% + securities tax 0.3%.  

---

## Key Findings

- Certain strategies **significantly outperform buy-and-hold** under WRC.  
- Example results (in-sample, 2016–2020):

| Ticker  | Strategy Type | Entry Condition | Exit Condition | Filter Condition | Annualized Strategy Return | Annualized B&H Return | p-value |
|---------|---------------|-----------------|----------------|------------------|----------------------------|-----------------------|---------|
| 2327.TW | Crossover     | DIF, MACD       | Close, MA_60   | -                | 1791.7134%                 | 558.7809%             | 0.004   |
| 2379.TW | Crossover     | K, D            | MA_20, MA_60   | -                | 524.9585%                  | 393.073%              | 0.000   |
| 1802.TW | Filter-based  | K, D            | RSI, RSI_MA250 | Close, MA_20     | 252.0746%                  | 44.9353%              | 0.004   |

- **KD indicator** appears most predictive among tested signals.  
- Out-of-sample (2021–2022), **many strategies remain robust even with transaction costs**.  
- Confirms that technical analysis can exploit inefficiencies in Taiwan’s equity market.  

---

## Features
- Implementation of **multiple technical analysis strategies** (e.g., moving average crossover, RSI filter-based strategies)  
- **Backtesting framework** to evaluate strategy performance  
- Application of **White’s Reality Check** for statistical validation  
- Modular pipeline for reproducibility and extensibility  

---

## Pipeline

| Step | Script              | Description                                          |
|------|---------------------|------------------------------------------------------|
| 1    | `get_data.py`       | Retrieve and preprocess raw stock data               |
| 2    | `reality_check.py`  | Implement strategies and apply White’s Reality Check |
| 3    | `check_missings.py` | Clean raw results and output for further analysis    |
| 4    | `stats_summary.py`  | Summarize results and format output                  |

---

## Usage

Run each step in sequence from the project root:

```bash
python src/pipeline/get_data.py
python src/pipeline/reality_check.py
python src/pipeline/check_missings.py
python src/pipeline/stats_summary.py
```
---

## Project Structure
```bash
TA-RealityCheck/
├── data/                # Processed, and intermediate data
├── results/             # Final results
├── src/                 # Source code
│   ├── config.py        # Path configuration
│   └── pipeline/        # Main pipeline scripts
│       ├── get_data.py
│       ├── reality_check.py
│       ├── check_missings.py
│       └── stats_summary.py
└── archive/             # Experimental code
```
⚠️ Processed and intermediate data is excluded from this repo due to file size.  
You can download the dataset here: [Google Drive Link](https://drive.google.com/drive/folders/1c_WK3x3L5riDjfHB3vbNx_8Wkiyex-nl?usp=sharing)  

After downloading, simply copy the two folders `ForMending/` and `Processed/` into the `data/` directory of this repo, replacing the existing ones if necessary.  
This will restore the complete dataset structure for reproducing the results.

---

## Future Work

- Expand universe beyond Taiwan 50 & Mid-Cap 100.
- Test additional technical indicators & multi-factor rules.
- Experiment with weekly / monthly frequency to reduce noise.

---

## Reference
- White, H. (2000). *A Reality Check for Data Snooping*. Econometrica.
- Sullivan, Timmermann, & White (1999). *Data‐snooping, Technical Trading Rule Performance, and the Bootstrap*. J. Finance.
- Hsu & Kuan (2005). *Reexamining the Profitability of Technical Analysis with Data Snooping Checks*. J. Financial Econometrics.
