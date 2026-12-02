# ✨ Premium Online Currency Converter

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/GUI-Tkinter-2CA5E0?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Design-Glassmorphism-8B5CF6?style=for-the-badge" />
  <img src="https://img.shields.io/badge/API-Frankfurter%20v2-00A67E?style=for-the-badge" />
  <img src="https://img.shields.io/badge/ML-scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
</p>

<p align="center">
  <strong>A Premium Glassmorphism Desktop Currency Converter Built with Python</strong>
</p>

<p align="center">
  Experience elegant currency conversion, historical exchange-rate analytics, intelligent insights, and professional reporting — all inside one modern Windows desktop application.
</p>

<p align="center">
  🌍 Convert &nbsp; • &nbsp; 📊 Analyze &nbsp; • &nbsp; 🤖 Explore &nbsp; • &nbsp; 📈 Compare
</p>

---

## 💎 Overview

**Premium Online Currency Converter** is a premium Windows desktop currency converter designed to combine modern visual design with practical financial data analysis.

Built using Python, Tkinter, Pillow, and the Frankfurter API v2, GlassFX provides reference exchange rates, accurate decimal-safe conversions, historical analytics, currency comparisons, persistent SQLite storage, and experimental machine learning insights.

Its signature frosted glassmorphism interface features translucent-looking panels, layered components, soft shadows, elegant typography, and a sophisticated dark visual environment.

Beyond basic currency conversion, GlassFX offers a complete workspace for exploring exchange-rate movements, monitoring target rates, managing conversion history, and generating professional reports.

> **Important:** GlassFX uses reference mid-market rates from official data sources. These are not guaranteed transaction rates. Machine learning outputs are experimental and are never used to calculate currency conversions.

---

## 🖥️ Application Showcase

Add your application screenshots inside `docs/screenshots/`.

| Dashboard | Currency Converter |
| :-------: | :----------------: |
|           |                    |

| Exchange Analytics | Currency Comparison |
| :----------------: | :-----------------: |
|                    |                     |

---

## 🚀 Core Features

### 📊 01. Smart Dashboard

A centralized financial overview providing a quick understanding of currency activity and exchange-rate movements.

- Total conversion statistics.
- Popular currency pair rates.
- USD/BDT, EUR/BDT, GBP/BDT.
- USD/EUR, USD/INR, USD/JPY.
- 30-day exchange-rate trends.
- Conversion activity charts.
- Recent conversion records.
- API connectivity and status indicators.

### 💱 02. Advanced Currency Converter

A powerful conversion workspace designed for speed, accuracy, and simplicity.

- Convert between supported currencies.
- Decimal-safe financial calculations.
- Instant source and target currency swapping.
- Smooth swap animation.
- Automatic exchange-rate caching.
- API retry and error handling.
- One-click result copying.
- Adjustable decimal precision.
- Full conversion calculation display.
- Automatic history saving.

### 📈 03. Exchange Rate Analytics

Explore historical exchange-rate behavior through interactive visualizations.

**Available time ranges:**

| Period | Description |
|---|---|
| 7 Days | Short-term movements |
| 30 Days | Monthly performance |
| 90 Days | Quarterly trends |
| 6 Months | Medium-term analysis |
| 1 Year | Long-term movements |
| Custom | User-defined date range |

**Analytical metrics:**
- Highest exchange rate.
- Lowest exchange rate.
- Average exchange rate.
- Percentage change.
- Overall trend classification.
- Historical exchange-rate charts.
- Interactive Matplotlib visualizations.

### 🌐 04. Currency Comparison

Compare one base currency against multiple target currencies.

- Multiple target currency selection.
- Automatic exchange-rate comparison.
- Ascending and descending sorting.
- Currency ranking.
- 30-day percentage movement.
- Interactive comparison bar charts.
- Easy identification of relative rate differences.

### ⭐ 05. Favorites Manager

Keep frequently used currency pairs accessible.

- Save favorite currency pairs.
- View saved pairs with reference rates.
- Remove unwanted favorites.
- Open saved pairs directly in the converter.
- Persistent favorite management.

### 📜 06. Conversion History

A comprehensive record-management system for previous conversions.

- Complete conversion history.
- Search functionality.
- Currency-based filtering.
- Date-range filtering.
- Sorting and pagination.
- Individual record deletion.
- CSV export.
- Excel export.
- PDF export.

### 🌍 07. Multi-Currency Converter

Convert one amount into multiple currencies simultaneously.

- Select multiple target currencies.
- Add or remove currency cards.
- Display individual conversion results.
- Copy individual converted amounts.
- Export multi-currency results.

### 🤖 08. AI & Machine Learning Insights

Premium Online Currency Converter integrates experimental machine learning modules for historical exchange-rate analysis.

| Module | Algorithm | Function |
|---|---|---|
| Trend Classification | Random Forest Classifier | Rising, Falling, or Stable classification |
| Anomaly Detection | Isolation Forest | Detect unusual rate movements |
| Experimental Forecast | Random Forest Regressor | Estimate future log returns |

**Machine Learning Capabilities:**
- Lagged return features.
- Moving-average ratios.
- Historical volatility analysis.
- Rolling z-score calculations.
- Anomaly identification.
- Horizon-based trend classification.
- Experimental forecasting.
- Chronological model evaluation.
- Comparison against a naive baseline.

All machine learning results are clearly labelled as experimental.

### 🔔 09. Exchange Rate Alerts

Create automated monitoring rules for selected currency pairs.

- Create custom exchange-rate alerts.
- Edit existing alert conditions.
- Delete alerts.
- Enable or disable monitoring.
- Periodic exchange-rate checks.
- Windows desktop notifications.
- Persistent alert configurations.

### ⚙️ 10. Settings & Customization

Personalize the application experience.

- Default source currency.
- Default target currency.
- Decimal precision.
- Accent color.
- Background customization.
- Font-size adjustment.
- API refresh interval.
- Cache management.
- Restart application option.
- About and application information.

---

## 🎨 Premium Glassmorphism UI

Premium Online Currency Converter is built around a sophisticated dark glassmorphism design philosophy.

**Visual design elements:**

- Frosted glass-inspired interface.
- Simulated transparent panels.
- Dark layered backgrounds.
- Soft shadows and subtle gradients.
- Rounded glass cards.
- Modern typography.
- Custom Pillow-rendered components.
- Elegant sidebar navigation.
- Modern buttons and input fields.
- Smooth interactive transitions.
- Professional chart styling.

**Typography preferences:**
1. Inter
2. Poppins
3. Segoe UI

The application automatically uses the first available supported font.

**Rendering approach:**

GlassFX uses plain Tkinter canvases and Pillow-rendered graphics to create its custom interface. Native Tkinter components are combined with custom-drawn visual elements.

> Tkinter does not provide native backdrop blur. GlassFX simulates the frosted-glass appearance using Pillow-rendered backgrounds and translucent-looking panels.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core application |
| Tkinter | Desktop GUI framework |
| Pillow | Image processing and custom rendering |
| Requests | HTTP/API communication |
| Frankfurter API v2 | Exchange-rate reference data |
| SQLite | Local database |
| Matplotlib | Charts and analytics |
| Pandas | Data processing |
| NumPy | Numerical operations |
| Scikit-learn | Machine learning |
| ReportLab | PDF generation |
| OpenPyXL | Excel exports |
| Threading | Background API operations |

---

## 📂 Project Architecture

```text
Premium Online Currency Converter/
│
├── main.py
├── config.py
├── requirements.txt
├── README.md
├── diagnose.py
│
├── api/
│   ├── currency_api.py
│   └── api_cache.py
│
├── database/
│   └── database.py
│
├── core/
│   ├── converter.py
│   ├── analytics.py
│   ├── currency_manager.py
│   ├── alert_manager.py
│   └── report_generator.py
│
├── ml/
│   ├── features.py
│   ├── trend_classification.py
│   ├── anomaly_detection.py
│   └── trend_prediction.py
│
├── ui/
│   ├── pages/
│   └── components/
│       ├── glass_card.py
│       ├── sidebar.py
│       ├── topbar.py
│       ├── buttons.py
│       ├── inputs.py
│       ├── dropdown.py
│       ├── notifications.py
│       ├── charts.py
│       └── common.py
│
├── tests/
│   ├── test_converter.py
│   ├── test_database.py
│   ├── test_api.py
│   ├── test_ml.py
│   ├── test_reports.py
│   └── test_render.py
│
├── assets/
│   └── flags/
│
├── docs/
│   └── screenshots/
│
├── exports/
│   ├── csv/
│   ├── excel/
│   └── pdf/
│
└── data/
    ├── Premium Online Currency Converter.db
    └── Premium Online Currency Converter.log
```

---

## 🧪 Testing & Diagnostics

### Run the Test Suite

Premium Online Currency Converter uses pytest for automated testing.

```bash
python -m pytest
```

### Diagnose UI Layout Issues

If a page appears empty or components are not positioned correctly, run:

```bash
python diagnose.py
```

The diagnostic utility:

- Opens application pages in a real Tkinter window.
- Builds and inspects page layouts.
- Generates a layout diagnostic report.
- Saves the report to `data/diagnose.txt`.

Application errors are logged to:

```text
data/Premium Online Currency Converter.log
```

---

## 🧠 Machine Learning Methodology

The System uses historical reference-rate observations to explore currency movements.

### 1. Trend Classification

**Algorithm:** Random Forest Classifier

Predicts whether the exchange-rate movement over the next `h` trading days is:

- Rising
- Falling
- Stable

**Input features:**
- Lagged returns.
- Moving-average ratios.
- Historical volatility.

The stable threshold is calculated using training data only.

### 2. Anomaly Detection

**Algorithm:** Isolation Forest

Identifies unusual historical rate movements using:

- Daily returns.
- Rolling z-scores.
- Deviation from the 20-day moving average.

### 3. Experimental Forecasting

**Algorithm:** Random Forest Regressor

Estimates the `h`-day future log return using historical lag features.

**Evaluation methodology:**

- Chronological train/test splitting.
- Last 25% reserved for testing.
- A gap equal to the prediction horizon.
- Comparison against a naive baseline.
- MAE and R² evaluation metrics.

This approach helps reduce temporal leakage between training and testing observations.

**Model reliability safeguards:**

- No random shuffling of time-series observations.
- No training-label overlap across the evaluation gap.
- Stable classification threshold derived from training data.
- No displayed confidence score because probabilities are not calibrated.
- Clear messages when historical data is insufficient.
- Explicit indication when the model does not outperform the naive baseline.

> **Machine learning is analytical only.** Its output never replaces the API rate or changes the currency conversion calculation.

---

## 🔒 Privacy & Data Handling

The System is designed for local desktop usage.

- Conversion records are stored locally.
- Favorites and settings are saved in SQLite.
- Cached exchange rates support offline access.
- API requests retrieve reference exchange-rate information.
- No payment processing is performed.
- No actual currency transactions are initiated.

---

## ⚠️ Limitations

- Exchange rates are daily reference rates, not live tick-by-tick market prices.
- Rates may differ from bank, card-network, and money-transfer provider rates.
- Historical data availability depends on the API.
- Internet connectivity is required for retrieving new rates.
- Offline conversion may use cached and potentially stale rates.
- Tkinter does not support native backdrop blur; the glass appearance is simulated using Pillow.
- The native Windows title bar is retained for reliable resizing, snapping, and taskbar behavior.
- Accent color and font-size changes apply after restarting the application.
- Forecasting results are experimental and may perform no better than a simple no-change baseline.

---

## 🔮 Future Enhancements

Potential improvements for upcoming versions:

- [ ] Additional exchange-rate data providers.
- [ ] More advanced forecasting algorithms.
- [ ] Enhanced currency comparison tools.
- [ ] Additional dashboard visualizations.
- [ ] Customizable chart themes.
- [ ] More advanced alert conditions.
- [ ] Extended historical data analysis.
- [ ] Additional export templates.
- [ ] Enhanced offline analytics.

---

## ⚖️ Disclaimer

Premium Online Currency Converter is developed for informational, educational, and analytical purposes.

Exchange rates displayed by this application are reference mid-market rates from central banks and other official sources through the Frankfurter API. They are not guaranteed transaction rates and may differ from the rates offered by banks, card networks, and money-transfer providers.

Machine learning classifications, anomaly detection, and forecasts are experimental analytical outputs. They must not be interpreted as financial advice, guaranteed predictions, or recommendations to buy or sell currencies.

The application does not execute financial transactions or exchange actual money.

---

## 👨‍💻 Developer

**ZaBir Hasan**

<p align="center">
  <strong>Currency Conversion, Reimagined.</strong>
  <br>
  Designed with precision. Built with Python. Inspired by modern fintech.
  <br>
</p>
