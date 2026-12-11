# WBES Country Analysis Assistant

**Task 2 — Data Analysis | World Bank Enterprise Surveys (WBES)**  
**Implementation:** Python command-line application  
**Demonstration:** Uganda (2025), benchmarked against Rwanda (2023), Tanzania (2023), Sub-Saharan Africa and low-income economies  
**Deliverable:** English-language country diagnostic, limited to three A4 pages, with machine-readable supporting evidence.

> **Start here:** Install the dependencies and run `python main.py --country Uganda --offline --output results/uganda_demo` to reproduce the bundled demonstration without downloading survey files or obtaining an AI API key. To generate a new AI narrative, configure an OpenAI API key as described in Section 4.

---

## Contents

1. [Purpose and scope](#1-purpose-and-scope)
2. [Project structure and requirements](#2-project-structure-and-requirements)
3. [Installation and first run](#3-installation-and-first-run)
4. [OpenAI API key: obtain and configure](#4-openai-api-key-obtain-and-configure)
5. [Execution modes and command-line options](#5-execution-modes-and-command-line-options)
6. [End-to-end processing algorithm](#6-end-to-end-processing-algorithm)
7. [Benchmarking methodology](#7-benchmarking-methodology)
8. [AI analysis and safeguards](#8-ai-analysis-and-safeguards)
9. [Input data formats and schema](#9-input-data-formats-and-schema)
10. [Output files and their schemas](#10-output-files-and-their-schemas)
11. [Demonstration and interpretation](#11-demonstration-and-interpretation)
12. [Validation and troubleshooting](#12-validation-and-troubleshooting)
13. [Limitations and further development](#13-limitations-and-further-development)
14. [Reproducibility and submission checklist](#14-reproducibility-and-submission-checklist)
15. [Official references](#15-official-references)

---

## 1. Purpose and scope

The application converts published World Bank Enterprise Surveys (WBES) indicators into a concise comparative diagnostic of a selected economy. It identifies relative strengths, areas of weakness and the constraints most frequently reported by surveyed firms. It then uses an AI model, when configured, to interpret the calculated evidence and generate an analytical narrative.

The primary user interaction is selecting a country. The program handles retrieval, indicator selection, comparison, interpretation and report creation. The solution is independent of Task 1: no retail establishment records, geographic coordinates or OpenStreetMap data are required.

### Design principles

| Principle | Implementation |
|---|---|
| Reproducibility | Command-line parameters, bundled demonstration data, documented calculation rules and exported evidence |
| Evidence before interpretation | Python calculates comparisons before the AI receives any data |
| Transparency | Survey years, benchmark definitions, sources and narrative mode are preserved |
| Portability | Python and ReportLab; no dependency on a specific IDE, cloud platform or database |
| Low setup effort | No World Bank API key and no manual survey-file download for online mode |
| Graceful degradation | A bundled data snapshot and labeled narrative fallback are available |
| Report discipline | A fixed three-page PDF layout with supporting details exported separately |

The program uses published aggregate indicators rather than firm-level microdata. It is a diagnostic tool, not an econometric causal model, and does not estimate survey weights or standard errors itself.

## 2. Project structure and requirements

### 2.1 Repository layout

```text
Task2/
├── main.py                  # Application, calculation rules, prompt and PDF layout
├── requirements.txt         # External Python dependency
├── README.md                # This technical and user guide
├── wbes_data.csv             # Bundled published WBES indicator snapshot
├── uganda_ai.json            # Cached AI narrative for the Uganda demonstration
└── results/                 # Generated files (or a custom --output directory)
    ├── Uganda_WBES_report.pdf
    ├── benchmark.csv
    ├── benchmark.json
    ├── ai_input.txt
    └── narrative.json
```

> The application is self-contained in `main.py`. The AI prompt is embedded in the `PROMPT` constant; an additional `prompt.md` file is not required by this version. The CSV and cached narrative must remain beside `main.py` for the bundled demonstration.

### 2.2 Software and service requirements

| Component | Requirement | Purpose |
|---|---|---|
| Python | 3.8+ targeted; 3.11 recommended | Execute the application |
| ReportLab | `reportlab>=3.6,<5` | Render the PDF |
| World Bank Indicators API | Internet access in online mode | Retrieve WBES data and metadata |
| OpenAI API | Optional project key, model access and available billing/quota | Generate new AI analysis |
| Terminal | macOS, Linux or Windows | Run installation and execution commands |
| PDF reader | Any standard reader | Inspect generated report |

The code uses Python standard-library modules including `argparse`, `csv`, `json`, `datetime`, `statistics`, `math`, `re`, `pathlib`, `urllib.request`, `urllib.parse` and `concurrent.futures`. It does not require `pandas`, `numpy`, an OpenAI Python SDK or a separate database. The virtual environment is recommended but not mandatory. Python 3.8 compatibility is a design target, not a claim that every operating system and every allowed dependency version has been tested.

## 3. Installation and first run

### 3.1 Prepare the files

Extract the supplied ZIP into a directory of your choice. Open a terminal in that directory (or open the directory as a PyCharm/VS Code project and use its terminal). Confirm that `main.py`, `requirements.txt`, `wbes_data.csv` and `uganda_ai.json` are present.

### 3.2 macOS and Linux

```bash
cd /path/to/Task2
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Replace `/path/to/Task2` with the actual location of the extracted directory. Use an installed supported Python version if `python3` refers to an older interpreter.

### 3.3 Windows (PowerShell)

```powershell
cd 'C:\path\to\Task2'
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, there is no need to change machine-wide execution policies. Use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --country Uganda --offline --output results/uganda_demo
```

On macOS/Linux, the equivalent direct interpreter is `.venv/bin/python`.

### 3.4 Verify the installation

```bash
python --version
python -c "import reportlab; print(reportlab.Version)"
python main.py --help
```

The last command displays the supported parameters without retrieving survey data.

### 3.5 Reproduce the bundled report first

```bash
python main.py --country Uganda --offline --output results/uganda_demo
```

If no OpenAI key is configured, the expected console summary is:

```text
Finished: results/uganda_demo/Uganda_WBES_report.pdf
Data: Bundled WBES country-profile snapshot
Narrative: Cached ChatGPT demonstration analysis
```

The five output files described in Section 10 should appear in `results/uganda_demo/`. The bundled snapshot already contains the country-profile indicators, so this command does not need a network connection once dependencies have been installed, **provided no OpenAI key is configured**. With a key, `--offline` still permits a live AI call; use `--offline --no-ai` to guarantee that the application itself makes neither World Bank nor OpenAI requests.

## 4. OpenAI API key: obtain and configure

### 4.1 Which credential is required?

The World Bank Indicators API used here is public and does not require a token. A separate OpenAI API key is required only when requesting a newly generated AI narrative. It is a secret credential used for authentication, not the same as a model's input/output token count.

| Service | Credential | Required? |
|---|---|---|
| World Bank | None for the public API used here | No |
| OpenAI | `OPENAI_API_KEY` | Only for live AI generation |
| Local demonstration | Bundled data and narrative files | No API key |

### 4.2 Create an OpenAI API key

1. Sign in to the [OpenAI API Platform](https://platform.openai.com/).
2. Select or create the project in which the application will run.
3. Open the project's **API keys** page (direct entry: [platform.openai.com/api-keys](https://platform.openai.com/api-keys)).
4. Create a new secret key and select the appropriate project and permissions. The key needs permission to make Chat Completions requests.
5. Copy the secret when it is displayed and store it securely. The complete secret is displayed at creation; if it is lost, create a replacement.
6. Check the project's billing, available quota and model access. ChatGPT subscription billing and API billing are separate. API usage may incur charges according to the model and token usage. See the official [pricing page](https://platform.openai.com/pricing/).

### 4.3 Set the key as an environment variable

Run the following in the same terminal that will execute `main.py`. Replace `YOUR_API_KEY` with the actual key locally. Never send the real value to an evaluator, chat or public repository.

**macOS / Linux**

```bash
export OPENAI_API_KEY='YOUR_API_KEY'
```

**Windows PowerShell**

```powershell
$env:OPENAI_API_KEY = 'YOUR_API_KEY'
```

**Windows Command Prompt**

```cmd
set "OPENAI_API_KEY=YOUR_API_KEY"
```

These examples configure the current shell session. Avoid storing the literal key in reusable scripts; depending on shell settings, typed commands may be retained in shell history. On macOS/Linux, a hidden prompt can be used instead (Bash):

```bash
read -rsp 'OpenAI API key: ' OPENAI_API_KEY; echo
export OPENAI_API_KEY
```

Verify that a value exists **without printing it**:

```bash
python -c "import os; print('API key configured:', bool(os.getenv('OPENAI_API_KEY')))"
```

Expected output: `API key configured: True`.

### 4.4 Choose a model and generate a fresh narrative

The default model in the code is `gpt-4.1-mini`. If it is unavailable to your project, choose an accessible Chat Completions model that supports JSON-object output and set `OPENAI_MODEL`.

```bash
# macOS/Linux — optional override
export OPENAI_MODEL='gpt-4.1-mini'

# Fastest live AI demonstration: use the bundled WBES data
python main.py --country Uganda --offline --output results/uganda_live_ai

# Live World Bank retrieval plus live AI generation
python main.py --country Uganda --strict-online --output results/uganda_online
```

PowerShell equivalent for the optional model override:

```powershell
$env:OPENAI_MODEL = 'gpt-4.1-mini'
```

The application uses `urllib.request` to send an authenticated HTTPS POST to `https://api.openai.com/v1/chat/completions`. The API key is read from the environment and inserted into the authorization header. No SDK installation is needed.

**Check the actual outcome:** The console and `narrative.json` must show `Live OpenAI analysis (review required)` for a successful new AI response. A cached or deterministic label indicates that a new live response was not used. A valid API key alone does not guarantee success if the model, billing, network or response validation fails.

### 4.5 PyCharm configuration (optional)

For IDE execution, open **Run → Edit Configurations**, create or edit a Python run configuration for `main.py`, select the project's interpreter and working directory, add arguments such as `--country Uganda --offline --output results/uganda_live_ai`, and configure the environment variable locally. IDE versions may present the fields differently. The terminal method above is sufficient and avoids IDE-specific assumptions.

### 4.6 Credential security

- Never hard-code the key in `main.py`, the README, a shared run configuration or an output file.
- A `.env` file is **not automatically loaded** by this implementation. If using one, explicitly load its values securely into the environment first.
- Exclude `.venv/`, `__pycache__/`, `.env`, `.idea/` and any secret files from Git and the submission ZIP.
- The program sends aggregate WBES evidence to OpenAI, not the raw Task 1 establishment database. Review the prompt contents if organizational data-handling rules apply.
- Revoke and replace any key accidentally disclosed. An evaluator must use their own API credentials.

## 5. Execution modes and command-line options

Data retrieval mode and narrative generation mode are independent settings.

| Desired operation | Command (append a unique `--output` path if desired) |
|---|---|
| Reproduce bundled Uganda data | `python main.py --country Uganda --offline` |
| Fully local, deterministic run | `python main.py --country Uganda --offline --no-ai` |
| Fresh AI using bundled data | Set API key; `python main.py --country Uganda --offline` |
| Live data with automatic data fallback | `python main.py --country Uganda` |
| Require live WBES retrieval | `python main.py --country KEN --strict-online` |
| Specify comparators | `python main.py --country UGA --peers RWA TZA` |
| Use a different bundled country | `python main.py --country Rwanda --offline --no-ai --output results/rwanda` |
| Live data, no AI call | `python main.py --country KEN --strict-online --no-ai --output results/kenya` |

### Parameter reference

| Argument | Default | Behavior |
|---|---|---|
| `--country COUNTRY` | `Uganda` | Online: World Bank country name, ISO2 or ISO3 code. Offline: Uganda, Rwanda, Tanzania or their ISO3 aliases (UGA, RWA, TZA). |
| `--peers PEER [PEER ...]` | Automatic | Override the named comparator economies. Provide names/codes separated by spaces; quote multiword names. |
| `--window YEARS` | `5` | Live comparison window; integer from 0 to 10. It does not filter the bundled offline snapshot. |
| `--offline` | Off | Skip World Bank requests and use the bundled CSV. Does not disable OpenAI requests. |
| `--strict-online` | Off | Propagate online retrieval failure instead of switching to bundled data. Does not force live AI success. Do not combine with `--offline`. |
| `--no-ai` | Off | Bypass both new AI calls and cached AI narrative; generate deterministic summaries. |
| `--output DIRECTORY` | `results` | Create the specified output directory and write the five deliverables there. |
| `--help` | — | Print usage information. |

**Prevent overwritten evidence:** Four supporting filenames are constant regardless of country. Repeated runs in the same output directory overwrite those files and the same country's PDF; PDFs from other countries can remain. Use a separate directory per run, for example:

```bash
python main.py --country Uganda --offline --output results/uganda_2025
python main.py --country Rwanda --offline --no-ai --output results/rwanda_2023
```

The fallback dataset supports only three countries. A new country such as Kenya requires successful online retrieval. Do not interpret a fallback error as evidence that WBES has no survey for that economy.

---

## 6. End-to-end processing algorithm

### 6.1 Pipeline diagram

```mermaid
flowchart TD
    A[Country and optional peers] --> B{Offline data mode?}
    B -- No --> C[Retrieve country metadata and indicator catalog]
    C --> D[Download selected WBES series via API]
    D --> E[Select target and comparator survey years]
    E --> F[Calculate custom regional and income medians]
    D -. Retrieval failure and fallback allowed .-> G[Load bundled WBES snapshot]
    B -- Yes --> G
    G --> H[Read published group estimates and peer values]
    F --> I[Calculate gaps and rank findings]
    H --> I
    I --> J[Write benchmark CSV and JSON]
    J --> K[Build evidence-only AI prompt]
    K --> L{AI enabled and key available?}
    L -- Yes --> M[Request and validate AI JSON]
    L -- No --> N[Cached narrative or deterministic summary]
    M -. AI failure .-> N
    M --> O[Save narrative and generate PDF]
    N --> O
```

In plain text: **input → data retrieval → validation and selection → peer comparison → deterministic ranking → AI interpretation → reproducible exports → three-page report**.

### 6.2 Processing stages and intermediate information

| Stage | Code functions | Information produced |
|---|---|---|
| 1. Parse input | `main()` | Target country, optional peers, year window, execution flags and output directory |
| 2. Resolve economy | `country_metadata()`, `resolve()` | Standard World Bank country code, name, geographic region and income classification |
| 3. Discover indicators | `series_catalog()` | Selected indicator codes, source labels, topics, directions and units |
| 4. Retrieve values | `wb()`, `http_json()`, `fetch_series()` | Nonmissing numeric observations indexed by economy, year and indicator |
| 5. Align years | `online()` | Latest selected target year and nearest eligible year for each comparator |
| 6. Build benchmarks | `online()` or `offline()` | Regional and income estimates, named comparator values, live group counts and source references |
| 7. Calculate diagnostic | `rank_result()` | Signed gaps, up to five relative strengths, up to five relative weaknesses, ranked obstacle shares |
| 8. Persist evidence | `main()` | `benchmark.csv` and `benchmark.json` |
| 9. Interpret evidence | `narrative()` | Full AI instruction and evidence (`ai_input.txt`); validated four-section narrative or labeled fallback |
| 10. Render report | `make_pdf()` | Three A4 pages with comparative tables, priorities, peer comparisons and methodology |

### 6.3 Live data retrieval details

The API base URL is `https://api.worldbank.org/v2`; the configured WBES source ID is `13`. The country endpoint supplies current geographic and income classifications. The indicator endpoint is filtered by the source ID, then indicator names are matched against the regular expressions defined in `RULES`.

Selected topics include growth, access to finance, infrastructure, corruption, regulation, informal competition, innovation and firms' reported biggest obstacles. The rules choose up to one matching series per directional pattern and independently collect qualifying biggest-obstacle series. Metadata-name matching is heuristic, so series definitions should be inspected. The live catalog is not guaranteed to contain the same 28 indicators as the bundled snapshot.

The `wb()` function requests JSON pages, handles the response pagination and raises an error on an unexpected response. `fetch_series()` groups indicator codes into batches of five and uses up to four concurrent workers. Only finite numeric values with numeric years are retained; missing values are not converted into zero. The initial target retrieval covers 2006 through the current UTC year. Comparator retrieval is restricted to the chosen target year plus or minus the requested window.

The program selects the latest year with any selected target observations and requires at least five indicators and at least one biggest-obstacle indicator in that year. It fails rather than silently substituting an older target survey year if this condition is not met.

No raw World Bank response cache is written by the current version. The selected evidence is saved as CSV/JSON instead; an online rerun can reflect updates to the API or classifications.

### 6.4 Bundled data route

The `offline()` function reads `wbes_data.csv` from the project directory. It selects the latest included year for the target, retrieves other included countries' nearest available years and matches values by indicator label. It uses the published regional and income estimates associated with the target profile, rather than recomputing medians from the other two countries.

If an online retrieval or comparison step raises an exception, `main()` prints the error and attempts this route unless `--strict-online` is set. The recorded `online_error` in the resulting JSON preserves the reason for fallback when fallback succeeds.

## 7. Benchmarking methodology

### 7.1 Selection of comparator economies

In live mode, the target economy is excluded from all comparator pools. Each other economy contributes at most one year, selected by proximity to the target year. An earlier survey year is preferred when equally distant. Default named peers (up to three) prioritize the same region, same income group, proximity of survey year and available indicator coverage. If the regional pool is empty, the income pool is used; if both are empty, other available economies are considered. These rules do not calculate economic-distance scores based on GDP, population or industrial structure.

The user can override named peers explicitly. This does not change the membership of the regional and income benchmark pools. A requested live peer without eligible observations in the year window causes an error. In offline mode the only default peers are the other economies included in the bundled CSV.

### 7.2 Regional and income-group comparison

| Mode | Benchmark calculation |
|---|---|
| Live API | Unweighted median across available other economies in the relevant group, for each indicator; minimum three nonmissing economy observations |
| Bundled snapshot | Published regional and income estimates taken directly from the target WBES country profile |

Live medians are custom comparator statistics, **not official World Bank regional aggregates**. Group counts vary by indicator and represent economies, not individual surveyed firms. The offline data does not include the equivalent group counts. Current World Bank country classifications are used in live mode; they need not match historical survey-year classifications.

### 7.3 Gap calculations and ranking

For each indicator with a corresponding benchmark:

```text
Regional gap = Target value − Regional benchmark
Income gap   = Target value − Income-group benchmark
Directional score = Regional gap × Direction
```

For percentages, gaps are measured in **percentage points**, not relative percentage changes. The code assigns direction `+1` when larger values are treated as favorable and `−1` when smaller values are treated as favorable. This is a diagnostic convention, not a causal or welfare judgment. The stored gaps are not direction-adjusted; the directional score is used for sorting but is not exported as a separate field.

| Directional score | Interpretation |
|---|---|
| Positive | Relative strength |
| Negative | Relative weakness |
| Zero | Not ranked as a strength or weakness |
| Missing | Cannot be ranked against the region |

Only non-obstacle indicators measured in `%` and with a regional benchmark enter the strength/weakness ranking. Up to five entries are retained in each ranked list. Non-percentage indicators can remain in the evidence file without entering those rankings. Biggest-obstacle shares are sorted separately, from the highest to the lowest target-country share, regardless of regional gaps. No overall composite score is calculated.

**Example:** Uganda's real annual sales growth is 20.2% versus 6.0% for the published regional estimate. The regional gap is +14.2 percentage points, and the indicator direction is +1, making this a relative strength. For the share of firms experiencing electrical outages (79.9% versus 71.9%), the regional gap is +8.0 points; because direction is −1, the comparison is classified as a relative weakness.

## 8. AI analysis and safeguards

### 8.1 Separation of numeric evidence and interpretation

Python performs the statistical comparisons. The AI receives the already calculated benchmark object, including target values, survey years, available comparator values, benchmark methodology and rankings. The model is instructed to use only this evidence, not external knowledge or invented numbers. This separation makes the calculations auditable independently of the narrative.

### 8.2 Model request and expected output

The embedded prompt requests a JSON object with four English string fields and a maximum of 95 words per field:

| Field | Analytical purpose |
|---|---|
| `strengths` | Summarize comparatively favorable indicators with evidence |
| `constraints` | Identify the largest reported obstacles and relevant comparisons |
| `triangulation` | Compare firms' perceptions with other survey indicators |
| `implications` | Suggest follow-up diagnostic questions and caveats |

The code requests JSON-object output from Chat Completions, parses the returned content and checks that the four required fields are strings. It does not automatically enforce the requested word limit or verify each factual claim against the benchmark. Human review is essential. AI text can vary between runs; the Python benchmarking rules remain deterministic for a fixed evidence snapshot.

### 8.3 Narrative fallback behavior

| Mode label recorded in output | When used |
|---|---|
| `Live OpenAI analysis (review required)` | Key is configured, AI is not disabled and a valid response is received |
| `Cached ChatGPT demonstration analysis` | Live AI not used or failed; bundled Uganda 2025 data with Rwanda and Tanzania as peers; AI not disabled |
| `Deterministic fallback (not AI-generated)` | No applicable cached narrative, no usable live response, or `--no-ai` specified |

The deterministic route describes the top three strengths, obstacles and weaknesses and appends a standard diagnostic caution. It is intentionally labeled as non-AI output. The cached Uganda narrative was prepared during the demonstration; it is not regenerated in every offline run. If the underlying CSV is edited, the cached narrative may no longer match; use a fresh AI call or `--no-ai` in that case.

The full prompt is saved even if AI is disabled or falls back. It can be independently inspected and, if desired, used for manual AI analysis. The script does not automatically import a manually generated response.

---

## 9. Input data formats and schema

### 9.1 Online JSON

The World Bank API supplies JSON responses consisting of pagination metadata and records. Indicator observations include economy and indicator identifiers, year and value. Country metadata includes economy name, codes, region and income classification. These responses are consumed directly and transformed into in-memory Python dictionaries and lists; no manual Excel download is needed.

### 9.2 Bundled input: `wbes_data.csv`

A UTF-8, comma-separated, long-format table of published WBES estimates. Each row corresponds to a country-year-indicator combination. The included file has 84 rows (28 indicator records per economy across Uganda, Rwanda and Tanzania). The following columns are used:

| Column | Type | Description |
|---|---|---|
| `country` | String | Economy name |
| `year` | Integer | Survey year |
| `region` | String | Region stated in the profile |
| `income_group` | String | Income group stated in the profile |
| `topic` | String | Analytical theme; `obstacle` receives special ranking treatment |
| `indicator` | String | Indicator label; also the offline matching key |
| `unit` | String | `%` or `count` in the bundled data |
| `direction` | Integer | +1 favorable when higher; −1 favorable when lower |
| `value` | Number / blank | Target economy's published estimate |
| `region_value` | Number / blank | Published regional estimate |
| `income_value` | Number / blank | Published income-group estimate |
| `source_url` | String | URL of the WBES country-profile document |
| `source_page` | String | Recorded page reference in that document |

Example record (selected fields):

```csv
country,year,indicator,unit,direction,value,region_value,income_value
Uganda,2025,Real annual sales growth,%,1,20.2,6,4.1
```

### 9.3 Bundled input: `uganda_ai.json`

A UTF-8 JSON object containing the four narrative sections (`strengths`, `constraints`, `triangulation`, `implications`) for the Uganda demonstration. It is used only under the specific fallback conditions in Section 8.3. It is not a statistical data source and does not replace the CSV calculations.

## 10. Output files and their schemas

All outputs are written to `results/` by default. Use `--output` to isolate runs. Five files are generated on a successful execution.

| Output file | Format | Primary purpose |
|---|---|---|
| `<country>_WBES_report.pdf` | PDF, A4, 3 pages | Human-readable submission |
| `benchmark.csv` | UTF-8 CSV with BOM | Flat table for Excel, Python, R or other analytical software |
| `benchmark.json` | UTF-8 JSON | Structured analytical evidence, rankings and methodology |
| `ai_input.txt` | UTF-8 plain text | Complete AI prompt and JSON evidence sent or prepared for the model |
| `narrative.json` | UTF-8 JSON | Full analytical narrative and actual generation mode |

### 10.1 `<country>_WBES_report.pdf`

The primary deliverable. The filename is derived from the resolved country name, with spaces and other unsupported characters replaced by underscores. For Uganda it is `Uganda_WBES_report.pdf`.

| Page | Contents |
|---|---|
| **1 — Comparative performance** | Country and survey year, region and income group, comparator countries and years, strengths narrative, top strengths and relative weaknesses tables |
| **2 — Priority growth constraints** | Constraints narrative, up to seven highest reported biggest-obstacle shares, regional and income comparisons, triangulation text and interpretation caution |
| **3 — Interpretation and methodology** | Diagnostic priorities, selected comparisons against up to three named peers, data mode, group methodology, methodological caveats, sources and narrative generation mode |

ReportLab uses three fixed pages and limits the rendered text lines. The PDF is a concise view, not a complete dump of every observation; long narrative sections may be truncated in the layout. The full text is preserved in `narrative.json`, and the complete selected comparisons in the benchmark exports. Inspect each rendered page before submission, especially for a new country or a new AI response.

### 10.2 `benchmark.csv`

One row per selected indicator with a nonmissing target-country value. Uganda's bundled demonstration produces 28 rows, excluding the header. The file contains numeric evidence, not AI prose. It can be opened in spreadsheet software or imported into a dataframe.

| Field | Meaning |
|---|---|
| `indicator` | Human-readable series label |
| `topic` | Analytical theme |
| `unit` | Measurement unit |
| `direction` | Direction used for ranking (+1 or −1) |
| `value` | Target economy estimate |
| `region_value` | Regional benchmark estimate |
| `income_value` | Income-group benchmark estimate |
| `gap_region` | Target minus regional benchmark |
| `gap_income` | Target minus income benchmark |
| `source_url` | Source reference for the target indicator/profile |
| `source_page` | Source profile page; bundled mode only |
| `code` | WBES indicator code; live mode only |
| `region_n` | Number of economies with nonmissing regional comparator values; live mode only |
| `income_n` | Number of economies with nonmissing income comparator values; live mode only |
| `<peer name> (<year>)` | One dynamically named column per selected peer, holding its estimate |

Blank numeric cells mean data unavailable or a benchmark not calculated. They are not zero. The target country, year, benchmark method and other run-level metadata are stored in `benchmark.json`, so retain the two files together. The CSV includes all selected target indicators, not just the top-ranked subset presented in the PDF.

### 10.3 `benchmark.json`

The most complete structured analytical artifact. It holds run-level metadata and nested indicator records. Its fields include:

| Key | Type | Contents |
|---|---|---|
| `country`, `year` | String, integer | Target economy and selected survey year |
| `region`, `income_group` | String | Benchmark classifications |
| `peer_years` | Object | Mapping from each named comparator to selected year |
| `metrics` | Array | All selected indicator records |
| `data_mode` | String | Live API or bundled snapshot provenance |
| `group_method` | String | Definition of group statistics |
| `strengths` | Array | Up to five ranked favorable comparisons |
| `weaknesses` | Array | Up to five ranked unfavorable comparisons |
| `obstacles` | Array | Reported biggest-obstacle shares, sorted descending |
| `retrieved_utc` | String | UTC timestamp of the application run (not the original survey date) |
| `group_year_window` | Integer | Live comparator window; live mode only |
| `region_years`, `income_years` | Objects | Selected years for eligible group economies; live mode only |
| `online_error` | String | Original online error when successful fallback follows an online attempt |

Each metric includes the corresponding CSV fields, but peer observations are represented as a nested `peers` object rather than dynamic columns. Missing values are JSON `null`. Example metric (actual Uganda snapshot values):

```json
{
  "indicator": "Real annual sales growth",
  "topic": "performance",
  "unit": "%",
  "direction": 1,
  "value": 20.2,
  "region_value": 6.0,
  "income_value": 4.1,
  "gap_region": 14.2,
  "gap_income": 16.1,
  "peers": {"Rwanda": 25.7, "Tanzania": 13.4},
  "source_url": "https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/country/Uganda-2025.pdf",
  "source_page": "11"
}
```

The ranked arrays duplicate selected metric objects intentionally for convenient inspection and downstream processing. The JSON is evidence at the aggregate level, not the raw survey or a full archive of all comparator-level API observations.

### 10.4 `ai_input.txt`

Contains the complete text prompt and a serialized copy of the benchmark object. The prompt specifies the analytical role, evidence restrictions, four required sections, length guidance, survey-year and unit requirements, and cautions about causality and statistical significance.

This file is written before the narrative is requested, including in deterministic mode. It provides an audit trail of the intended model input but is not a provider response log and does not establish that a live request succeeded. It does not contain the API key.

### 10.5 `narrative.json`

Contains the full narrative used for PDF generation, including text that may not fit in the fixed report layout.

```json
{
  "mode": "Cached ChatGPT demonstration analysis",
  "strengths": "...",
  "constraints": "...",
  "triangulation": "...",
  "implications": "..."
}
```

The ellipses here are schema placeholders, not actual output. Inspect the real file for the complete analysis. The `mode` field distinguishes a live AI response, the cached demonstration and the deterministic fallback. The file does not currently preserve the exact live model ID, response ID, latency or token usage. These would be useful additions for a stronger audit trail.

---

## 11. Demonstration and interpretation

The bundled Uganda profile covers 2025; the two named comparator profiles cover 2023. The group estimates are those in Uganda's published profile. Illustrative values from the included CSV and benchmark results are shown below.

### Relative performance

| Indicator | Uganda | Region | Income group | Regional gap |
|---|---:|---:|---:|---:|
| Real annual sales growth | 20.2% | 6.0% | 4.1% | +14.2 pp |
| Annual employment growth | 15.6% | 7.6% | 9.0% | +8.0 pp |
| Firms using banks for investment | 52.2% | 20.9% | See evidence file | +31.3 pp |

The first two indicators reflect comparatively favorable reported growth; financing by banks is another favorable comparison under the implemented directional rules. These comparisons should not be read as evidence that growth is caused by bank financing.

### Largest reported obstacles in Uganda

| Rank | Obstacle | Share of firms |
|---:|---|---:|
| 1 | Tax rates | 41.2% |
| 2 | Access to finance | 15.9% |
| 3 | Practices of the informal sector | 9.9% |
| 4 | Tax administration | 7.9% |
| 5 | Electricity | 6.5% |

The figures represent the share of surveyed firms reporting each factor as their biggest obstacle, not an estimated reduction in growth. The analytical narrative can use this ranking to identify investigation priorities, while triangulating perceptions against other indicators. The presence of strong bank use and substantial reported finance constraints, for example, can motivate examination of access across firm sizes and the terms and cost of credit.

## 12. Validation and troubleshooting

### 12.1 Recommended validation sequence

Run the bundled demonstration, then test a new offline country, and finally try live retrieval and live AI independently. Separating these steps makes it easier to identify failures.

```bash
python -m py_compile main.py
python main.py --country Uganda --offline --no-ai --output results/test_uganda
python main.py --country Rwanda --offline --no-ai --output results/test_rwanda
python main.py --country Kenya --strict-online --no-ai --output results/test_kenya
```

After configuring an OpenAI key, run `python main.py --country Uganda --offline --output results/test_ai` and check `narrative.json` for the live mode label.

### 12.2 Output checks

- Verify that all five files were created in the same output directory.
- Confirm that `country`, `year`, `data_mode` and `peer_years` in JSON match the intended run.
- Compare CSV rows against `metrics` in JSON and manually recalculate a sample of percentage-point gaps.
- Check that the largest obstacles are sorted by target value, and that missing group values are not treated as zero.
- Review AI numerical claims, units and survey years against the evidence. Confirm that the narrative mode is accurately disclosed.
- Open the PDF, verify the page count, and inspect for clipped text and misleading labels. Confirm that its conclusions are consistent with the benchmark and full narrative.

### 12.3 Common problems

| Symptom | Likely cause / action |
|---|---|
| `python: command not found` | Install Python or use `python3` / `py -3`; check the active interpreter. |
| `ModuleNotFoundError: reportlab` | Install dependencies using the same interpreter: `python -m pip install -r requirements.txt`. |
| Offline input file not found | Restore `wbes_data.csv` and `uganda_ai.json` beside `main.py`. |
| `Country not recognized` | Use the World Bank country name or ISO3 code. |
| `Offline snapshot supports Uganda, Tanzania and Rwanda only` | The requested country is not bundled. Retry with live access and `--strict-online`. |
| `Unexpected World Bank response` or timeout | Check internet access, proxies, API availability and source/catalog behavior; use the bundled snapshot for demonstration. |
| Insufficient latest-year coverage | The selected series do not meet the minimum diagnostic threshold. Review the catalog rules; no earlier year is automatically substituted. |
| Requested comparator lacks observations | Choose another peer or increase `--window` within 0–10 in live mode. |
| API HTTP 401 / 403 | Verify the OpenAI key, project permissions and model access. |
| API HTTP 429 | Check quota, billing and rate limits. The program may use a labeled narrative fallback. |
| Model unavailable or JSON-format error | Select an accessible compatible model with `OPENAI_MODEL`; review the actual console error. |
| Cached or deterministic narrative instead of live AI | Check the environment variable, remove `--no-ai`, inspect the error and rerun. |
| Old PDF or mixed supporting files | Use a new `--output` directory; do not rely on an existing PDF after a failed run. |

### 12.4 Verified versus unverified behavior

The supplied implementation has been syntax-checked and offline report generation previously tested for Uganda and Rwanda. Those demonstration PDFs were reported as three pages. The live World Bank and OpenAI calls could not be verified in the authoring environment because of network restrictions; therefore the live pathway remains implemented but unverified end to end. Successful execution must be confirmed locally. This README describes the actual code rather than certifying untested behavior.

## 13. Limitations and further development

| Current limitation | Consequence / possible enhancement |
|---|---|
| Indicator matching based on metadata names | Maintain a versioned mapping of approved series codes, units and definitions; validate matched series before use. |
| Only three economies in the snapshot | Expand to a versioned complete WBES extract; live retrieval is required for other countries in this version. |
| Live and offline group estimates differ methodologically | Report and compare like with like; preserve the data mode explicitly. |
| Different survey years and current classifications | Possible changes in comparability; consider narrower year windows and historically aligned classifications. |
| No standard errors or significance tests | Report differences descriptively; avoid claims of statistical significance. |
| Direction assumptions and unweighted rankings | Review indicator desirability and importance; conduct sensitivity checks rather than treating the order as a causal priority index. |
| Aggregate estimates only | Firm-size, sector and regional heterogeneity cannot be established; extend with subgroup data or microdata if required. |
| AI response validates field types only | Add programmatic factual consistency checks, length checks and explicit citations to metric identifiers. |
| No raw response archive or model execution log | Save input snapshots, checksums, exact model ID, response IDs and request metadata for stronger reproducibility. |
| Fixed PDF layout | Inspect every new report; add automated visual or layout checks for long text and non-percentage units. |
| No automatic retry/backoff or raw-data caching | Transient failures can interrupt live retrieval; implement rate-aware retries and versioned cache. |

Reported obstacles are perceptions; directional gaps are descriptive comparisons. Neither establishes a binding constraint in the causal economic sense. The survey's underlying population, methodology and years must be considered before generalizing to all firms or making policy recommendations.

## 14. Reproducibility and submission checklist

### What should be included

```text
YourName_Task2.zip
├── main.py
├── requirements.txt
├── README.md
├── wbes_data.csv
├── uganda_ai.json
├── results/
│   └── [chosen demonstration output directory, all five files]
└── AI_chat_history.md      # Or another available export of relevant AI interactions
```

`AI_chat_history.md` is a suggested filename: chat history must be added separately; the script does not export ChatGPT conversation history. Include the exact commands used and disclose the actual data and narrative modes. Keep the selected demonstration PDF within the three-page limit. If including multiple demonstration runs, clearly identify the primary submission.

- [ ] Dependencies install and the code runs in the chosen environment.
- [ ] The demonstrated country and peer set are clearly identified.
- [ ] All five supporting files are consistent with the same run.
- [ ] The report highlights relative strengths and reported constraints.
- [ ] Sources, survey years, benchmark methodology and limitations are documented.
- [ ] A second country can be executed with a different country argument.
- [ ] Live versus bundled data and AI versus deterministic output are accurately labeled.
- [ ] Code, README, inputs, outputs and relevant AI chat history are included.
- [ ] No API keys, private credentials, virtual environments or irrelevant cached files are included.
- [ ] The ZIP name includes the submitter's name and task number.

## 15. Official references

### World Bank data and methodology

- [World Bank Enterprise Surveys](https://www.enterprisesurveys.org/)
- [Enterprise Surveys data](https://www.enterprisesurveys.org/en/data)
- [Enterprise Surveys DataBank](https://databank.worldbank.org/source/enterprise-surveys)
- [World Bank Indicators API documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392)
- [WBES Uganda 2025 country profile](https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/country/Uganda-2025.pdf)
- [WBES Rwanda 2023 country profile](https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/country/Rwanda-2023.pdf)
- [WBES Tanzania 2023 country profile](https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/country/Tanzania-2023.pdf)

### OpenAI API configuration and security

- [OpenAI API Platform](https://platform.openai.com/)
- [API key management](https://platform.openai.com/api-keys)
- [Where to find an API key](https://help.openai.com/en/articles/4936850-where-do-i-find-my-openai-api-key)
- [Managing API projects](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform)
- [API key safety](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety)
- [ChatGPT and API billing](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)
- [API pricing](https://platform.openai.com/pricing/)

---

*Independent technical exercise based on published World Bank Enterprise Surveys data. This tool and its generated report are not official World Bank publications or endorsements.*
