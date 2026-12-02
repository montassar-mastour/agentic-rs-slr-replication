# Producing the section 3 figures in bibliometrix

Every **number** in `sections/3_bibliometric.tex` is already computed and verified by the
Python scripts here. What is missing is the **plots**. This file says exactly what to run.

## Input

`Data/synthesis/bibliometrix_pool_1271.csv` — the 1,271 screened records, written with
bibliometrix's own column names (`TI`, `AB`, `DE`, `SO`, `DT`, `PY`, `DI`).

⚠️ **`AU`, `CR`, `TC` and `C1` are empty in this file.** Authors, affiliations, citation counts
and reference lists come from OpenAlex instead (§3.4):

```bash
python3 scripts/bibliometrics/openalex_enrich.py   # fetch by DOI (title fallback) -> Data/openalex/*.jsonl
python3 scripts/bibliometrics/openalex_stats.py    # countries, sector, citations, lineage citation
```

## What runs, and what it produces

```r
library(bibliometrix)

M <- convert2df("Data/synthesis/bibliometrix_pool_1271.csv",
                dbsource = "isi", format = "csv")

# ---- WORKS: these use PY, SO, DT, DE only ----

# Fig 3.1  annual production -> should reproduce Table 3.1 exactly
#          (45 / 67 / 104 / 256 / 571 / 228 for 2021..2026)
res <- biblioAnalysis(M)
plot(res, k = 10, pause = FALSE)

# Fig 3.2  Bradford's law -> core zone should be 40 venues / 33.6%
bradford(M)

# Fig 3.3  KEYWORD CO-OCCURRENCE NETWORK  <- the important one
net <- biblioNetwork(M, analysis = "co-occurrences",
                     network = "keywords", sep = ";")
networkPlot(net, n = 40, Title = "Keyword co-occurrence",
            type = "fruchterman", labelsize = 0.8, cluster = "louvain")

# Fig 3.4  thematic map
thematicMap(M, field = "DE", n = 250, minfreq = 5)

# Fig 3.5  keyword trends over time
fieldByYear(M, field = "DE", timespan = c(2021, 2026), min.freq = 5)

# ---- WILL RETURN EMPTY: needs AU / CR / TC / C1 ----
# Lotka's law, co-citation, bibliographic coupling, CA over references,
# most-cited papers, collaboration and country networks.
```

## The one figure that matters most

**Fig 3.3, the keyword co-occurrence network.** Section 3.2 argues that language-model and
reinforcement-learning vocabularies avoid one another (lift **0.30**, 36 observed against 118
expected), while multi-agent and reinforcement-learning vocabularies attract (lift **1.39**).
The network plot is the visual form of that argument, and it is the figure that justifies the
review's model-agnostic screening rule.

Reproduce the numbers first, then plot:

```bash
python3 scripts/bibliometrics/tradition_association.py   # the lift table (Table 3.3)
python3 scripts/bibliometrics/keyword_network.py 8       # communities, for comparison
python3 scripts/bibliometrics/field_map_stats.py         # Tables 3.1, 3.2, 3.4
```

Note that Python community detection over this network gives modularity of only **0.067** —
the communities are weakly separated, and the louvain clustering in `networkPlot` will show
the same. **Do not claim visually distinct clusters.** The lift table is the evidence; the
network plot illustrates it. The section is written to match.

## Inserting the figures

`sections/3_bibliometric.tex` has no `\includegraphics` calls yet, so it compiles as it stands.
Add each figure next to the table it illustrates, and keep the caption stating its basis
(*n* = 1,271 for the field map, *n* = 69 for the corpus characterisation). Never let one figure
mix the two levels.
