# =============================================================================
# PAPER 1 — Agentic Recommender Systems (General + Technical)
# Systematic Review — Collection, Merging, Cleaning & PRISMA Tracking
# Last updated: Juillet 01, 2026
# =============================================================================
#
# DATABASES COVERED:
#   Automatic (API)  : OpenAlex, Semantic Scholar, arXiv, CORE, BASE
#   Manual export    : Scopus, Web of Science, IEEE Xplore, ACM
#
# SEARCH STRING — paste this in Scopus / WoS / IEEE / ACM:
#
#   ("recommender system" OR "recommendation system")
#   AND ("agentic" OR "autonomous agent" OR "AI agent" OR "multi-agent"
#        OR "large language model" OR "LLM" OR "RAG"
#        OR "retrieval augmented generation" OR "POMDP"
#        OR "markov decision process" OR "generative AI")
#
# EXPORT INSTRUCTIONS:
#   Scopus   → Results → Export → CSV → tick all fields incl. Abstract
#   WoS      → Export → Plain Text File → Full Record → All records
#   IEEE     → Export → CSV → Metadata + Abstract
#   Save files as: scopus_paper1.csv / wos_paper1.txt /
#                  ieee_paper1.csv  
# =============================================================================

library(bibliometrix)
library(openalexR)
library(stringr)
library(dplyr)
library(httr)
library(jsonlite)

# Run from the folder holding the database exports.
# =============================================================================
# PRISMA TRACKER
# =============================================================================

prisma        <- list()
sources_used  <- c()

log_prisma <- function(step, n, note = "") {
  prisma[[step]] <<- list(n = n, note = note)
  cat(sprintf("[PRISMA] %-50s : %d %s\n", step, n, note))
}

# =============================================================================
# HELPER — harmonise any data.frame to standard columns
# =============================================================================

std_cols <- c("TI", "AB", "DI", "PY", "SO", "DT", "DE")

harmonise <- function(df, src_name) {
  for (col in std_cols) {
    if (!col %in% names(df)) df[[col]] <- NA_character_
  }
  df$SOURCE_DB <- src_name
  df[, c(std_cols, "SOURCE_DB")]
}

db_list <- list()

# =============================================================================
# STEP 1A — MANUAL EXPORTS (place files in working directory)
# =============================================================================

cat("\n===== STEP 1A: Loading manual database exports =====\n")

# ── Scopus ───────────────────────────────────────────────────────────────────
if (file.exists("scopus_paper1.csv")) {
  tmp <- convert2df("scopus_paper1.csv", dbsource = "scopus", format = "csv")
  db_list[["scopus"]] <- harmonise(tmp, "Scopus")
  sources_used <- c(sources_used, "Scopus")
  cat("Scopus         :", nrow(db_list[["scopus"]]), "records\n")
}

# ── Web of Science ───────────────────────────────────────────────────────────
if (file.exists("wos_paper1.csv")) {
  wos_raw <- read.csv("wos_paper1.csv", stringsAsFactors = FALSE, encoding = "UTF-8")
  wos_bib <- data.frame(
    TI = if ("Article.Title" %in% names(wos_raw)) wos_raw[["Article.Title"]] else NA_character_,
    AB = if ("Abstract" %in% names(wos_raw)) wos_raw[["Abstract"]] else NA_character_,
    DI = if ("DOI" %in% names(wos_raw)) wos_raw[["DOI"]] else NA_character_,
    PY = if ("Publication.Year" %in% names(wos_raw)) as.character(wos_raw[["Publication.Year"]]) else NA_character_,
    SO = if ("Source.Title" %in% names(wos_raw)) wos_raw[["Source.Title"]] else NA_character_,
    DT = if ("Document.Type" %in% names(wos_raw)) wos_raw[["Document.Type"]] else NA_character_,
    DE = {
      ak <- if ("Author.Keywords" %in% names(wos_raw)) wos_raw[["Author.Keywords"]] else ""
      kp <- if ("Keywords.Plus"   %in% names(wos_raw)) wos_raw[["Keywords.Plus"]]   else ""
      combined <- trimws(paste(ifelse(is.na(ak), "", ak),
                               ifelse(is.na(kp), "", kp), sep = "; "))
      ifelse(combined == ";" | combined == "" | combined == "; ", NA_character_, combined)
    },
    stringsAsFactors = FALSE
  )
  db_list[["wos"]] <- harmonise(wos_bib, "Web of Science")
  sources_used <- c(sources_used, "Web of Science")
  cat("WoS            :", nrow(db_list[["wos"]]), "records\n")
}

# ── IEEE Xplore ──────────────────────────────────────────────────────────────
# IEEE CSV is read directly — convert2df does not support IEEE CSV reliably
if (file.exists("ieee_paper1.csv")) {
  ieee_raw <- read.csv("ieee_paper1.csv", stringsAsFactors = FALSE, encoding = "UTF-8")
  # IEEE CSV standard column names:
  # "Document Title", "Abstract", "DOI", "Publication Year", "Publication Title",
  # "Document Identifier", "Author Keywords"
  ieee_bib <- data.frame(
    TI = ieee_raw[["Document.Title"]],
    AB = ieee_raw[["Abstract"]],
    DI = ieee_raw[["DOI"]],
    PY = as.character(ieee_raw[["Publication.Year"]]),
    SO = ieee_raw[["Publication.Title"]],
    DT = dplyr::case_when(
      grepl("Conference", ieee_raw[["Document.Identifier"]], ignore.case = TRUE) ~ "CONFERENCE PAPER",
      grepl("Journal",    ieee_raw[["Document.Identifier"]], ignore.case = TRUE) ~ "ARTICLE",
      grepl("Magazine",   ieee_raw[["Document.Identifier"]], ignore.case = TRUE) ~ "MAGAZINE",
      grepl("Book|Chapter", ieee_raw[["Document.Identifier"]], ignore.case = TRUE) ~ "BOOK",
      TRUE ~ NA_character_
    ),
    DE = ieee_raw[["Author.Keywords"]],
    stringsAsFactors = FALSE
  )
  db_list[["ieee"]] <- harmonise(ieee_bib, "IEEE Xplore")
  sources_used <- c(sources_used, "IEEE Xplore")
  cat("IEEE Xplore    :", nrow(db_list[["ieee"]]), "records\n")
}



# =============================================================================
# STEP 1B — API SOURCES (fully automatic, no export needed)
# =============================================================================

cat("\n===== STEP 1B: Fetching from free APIs =====\n")


# ── OpenAlex ─────────────────────────────────────────────────────────────────
# 250M+ works. Anonymous `search=`/`*.search` requests are currently
# rate-limited by OpenAlex ("Anonymous search is temporarily rate-limited due
# to heavy load"), regardless of mailto — an API key is required to get past
# this. Set OPENALEX_API_KEY (free, from https://openalex.org/) to use one.
# NOTE: openalexR 3.0.1's own `api_key=` argument is broken — it sends the key
# as an `api_key:` HTTP header, which OpenAlex's API rejects with 401. The key
# only works as a URL query parameter, so we inject it via `options=` instead
# (oa_query() merges `options` straight into the query string).
# Use `title_and_abstract.search` (not bare `search`, which also matches full
# text and returns 100x more, mostly-irrelevant hits for these terms).
# Run multiple focused queries and combine for much better coverage
cat("Fetching OpenAlex...\n")
tryCatch({

  options(timeout = 300)

  oa_api_key <- Sys.getenv("OPENALEX_API_KEY")
  oa_options <- if (nzchar(oa_api_key)) list(api_key = oa_api_key) else NULL

  oa_fetch_retry <- function(..., max_tries = 4) {
    for (attempt in seq_len(max_tries)) {
      res <- tryCatch(
        oa_fetch(...),
        error = function(e) {
          cat("   attempt", attempt, "failed:", conditionMessage(e), "\n")
          NULL
        }
      )
      if (!is.null(res)) return(res)
      if (attempt < max_tries) {
        wait <- (2 ^ attempt) + runif(1, 0, 1)
        cat("   retrying in", round(wait, 1), "s...\n")
        Sys.sleep(wait)
      }
    }
    NULL
  }

  get_col <- function(df, candidates) {
    found <- candidates[candidates %in% names(df)]
    if (length(found) > 0) df[[found[1]]] else rep(NA_character_, nrow(df))
  }

  parse_oa <- function(oa_raw) {
    data.frame(
      TI = get_col(oa_raw, c("display_name", "title")),
      AB = get_col(oa_raw, c("abstract", "ab")),
      DI = gsub("https://doi.org/", "", get_col(oa_raw, c("doi"))),
      PY = as.character(get_col(oa_raw, c("publication_year"))),
      SO = get_col(oa_raw, c("primary_location.source.display_name",
                             "so", "source_display_name")),
      DT = get_col(oa_raw, c("type")),
      DE = sapply(seq_len(nrow(oa_raw)), function(i) {
        k <- tryCatch(oa_raw$keywords[[i]], error = function(e) NULL)
        if (is.data.frame(k) && nrow(k) > 0 && "display_name" %in% names(k))
          paste(k$display_name, collapse = ";") else ""
      }),
      stringsAsFactors = FALSE
    )
  }

  oa_queries <- c(
    "agentic recommender system",
    "agentic recommendation",
    "LLM recommender system",
    "large language model recommender system",
    "multi-agent recommender system",
    "multi-agent recommendation",
    "RAG recommender system",
    "retrieval augmented generation recommender system"
  )

  oa_results <- list()
  for (q in oa_queries) {
    cat("  OpenAlex query:", q, "\n")
    tmp <- oa_fetch_retry(
      entity = "works",
      title_and_abstract.search = paste0('"', q, '"'),
      from_publication_date = "2021-01-01",
      to_publication_date = "2026-07-01",
      per_page = 25,
      pages = 1:40,          # safety cap: 1,000 records/query max
      output = "dataframe",
      verbose = FALSE,
      mailto = Sys.getenv("OPENALEX_MAILTO"),
      options = oa_options
    )
    if (!is.null(tmp) && nrow(tmp) > 0) {
      tmp <- parse_oa(tmp)
      oa_results[[q]] <- tmp
      cat("   ->", nrow(tmp), "records\n")
    }
    Sys.sleep(runif(1, 1, 2))
  }
  
  if (length(oa_results) > 0) {
    oa_all <- do.call(rbind, oa_results)
    oa_all <- oa_all[!duplicated(tolower(trimws(oa_all$TI))), ]
    db_list[["openalex"]] <- harmonise(oa_all, "OpenAlex")
    sources_used <- c(sources_used, "OpenAlex")
    cat("OpenAlex TOTAL :", nrow(oa_all), "records\n")
  }
  
}, error = function(e) cat("OpenAlex failed:", conditionMessage(e), "\n"))
# ── Semantic Scholar ──────────────────────────────────────────────────────────
# Free API — register free key at semanticscholar.org/product/api
# Without key: very strict rate limit (expect 429 errors and slow results)
# With free key: 1 req/sec, much more reliable
# Set your key here:
SS_API_KEY <- Sys.getenv("SS_API_KEY")

cat("Fetching Semantic Scholar...\n")
tryCatch({
  ss_queries <- c(
    "agentic recommender system",
    "autonomous agent recommendation LLM",
    "large language model recommender system",
    "multi-agent recommendation",
    "RAG recommender system"
  )
  ss_records <- list()
  
  for (q in ss_queries) {
    cat("  SS query:", q, "\n")
    
    tryCatch({
      headers <- if (nchar(SS_API_KEY) > 0)
        add_headers("x-api-key" = SS_API_KEY)
      else
        add_headers()
      
      resp <- GET(
        "https://api.semanticscholar.org/graph/v1/paper/search",
        headers,
        query = list(
          query  = q,
          fields = "title,abstract,year,externalIds,venue,publicationTypes",
          limit  = 100,
          min_year = 2021,
          max_year = 2026
        )
      )
      
      cat("  HTTP status:", status_code(resp), "\n")
      
      if (status_code(resp) == 429) {
        cat("  Rate limited — waiting 120s then retrying...\n")
        Sys.sleep(120)
        resp <- GET(
          "https://api.semanticscholar.org/graph/v1/paper/search",
          headers,
          query = list(
            query  = q,
            fields = "title,abstract,year,externalIds,venue,publicationTypes",
            limit  = 100,
            min_year = 2021,
            max_year = 2026
          )
        )
        cat("  Retry status:", status_code(resp), "\n")
      }
      
      if (status_code(resp) == 200) {
        data <- tryCatch(
          fromJSON(content(resp, "text", encoding = "UTF-8")),
          error = function(e) { cat("  JSON parse error\n"); NULL }
        )
        if (!is.null(data) && !is.null(data$data) && length(data$data) > 0) {
          papers <- data$data
          n_papers <- length(papers$title)
          cat("  ->", n_papers, "records\n")
          str(papers)
          
          TI <- papers$title
          
          AB <- sapply(seq_len(n_papers), function(i) {
            tryCatch({
              x <- if (i <= length(papers$abstract)) papers$abstract[[i]] else NULL
              if (is.null(x) || is.na(x)) NA_character_ else as.character(x)
            }, error = function(e) NA_character_)
          })
          
          DI <- tryCatch({
            ext <- papers$externalIds
            if (is.data.frame(ext) && "DOI" %in% names(ext)) {
              as.character(ext$DOI)
            } else if (is.list(ext)) {
              # fallback: list-per-row structure
              sapply(ext, function(x) {
                if (is.list(x) && !is.null(x$DOI)) as.character(x$DOI) else NA_character_
              })
            } else {
              rep(NA_character_, n_papers)
            }
          }, error = function(e) rep(NA_character_, n_papers))
          
          PY <- as.character(papers$year)
          
          SO <- sapply(seq_len(n_papers), function(i) {
            tryCatch({
              x <- if (i <= length(papers$venue)) papers$venue[[i]] else NULL
              if (is.null(x) || is.na(x)) NA_character_ else as.character(x)
            }, error = function(e) NA_character_)
          })
          
          DT <- sapply(papers$publicationTypes, function(x) {
            if (is.null(x) || length(x) == 0) return(NA_character_)
            # Prefer the most "research-like" label if multiple are present
            if ("JournalArticle" %in% x) return("ARTICLE")
            if ("Conference"     %in% x) return("CONFERENCE PAPER")
            if ("Review"         %in% x) return("REVIEW")
            if ("Book"           %in% x) return("BOOK")
            toupper(x[1])
          }, USE.NAMES = FALSE)
          
          ss_records[[q]] <- data.frame(
            TI = TI, AB = AB, DI = DI, PY = PY, SO = SO, DT = DT,
            DE = rep(NA_character_, n_papers),
            stringsAsFactors = FALSE
          )
        } else {
          cat("  No data in response\n")
        }
      }
      Sys.sleep(if (nchar(SS_API_KEY) > 0) 1.5 else 5)
    }, error = function(e) cat("    Error processing query '", q, "':", conditionMessage(e), "\n"))
  }
  
  if (length(ss_records) > 0) {
    ss_all <- do.call(rbind, ss_records)
    ss_all <- ss_all[!duplicated(tolower(trimws(ss_all$TI))), ]
    db_list[["semantic_scholar"]] <- harmonise(ss_all, "Semantic Scholar")
    sources_used <- c(sources_used, "Semantic Scholar")
    cat("Semantic Scholar:", nrow(ss_all), "records\n")
  } else {
    cat("Semantic Scholar: 0 records returned.\n")
    cat("  -> Register a free API key at https://www.semanticscholar.org/product/api\n")
    cat("  -> Then set SS_API_KEY <- 'your_key' at the top of this section\n")
  }
}, error = function(e) cat("Semantic Scholar failed:", conditionMessage(e), "\n"))

# ── arXiv ─────────────────────────────────────────────────────────────────────
# Free, no key needed — best for very recent LLM/agent preprints (2024-2026)
# With retry logic and extended timeouts for reliability
cat("Fetching arXiv...\n")
tryCatch({
  arxiv_queries <- list(
    list(q = "agentic recommender system"),
    list(q = "agentic recommendation"),
    list(q = "autonomous agent recommendation"),
    list(q = "LLM recommender system"),
    list(q = "large language model recommendation"),
    list(q = "multi-agent recommender system"),
    list(q = "multi-agent recommendation"),
    list(q = "RAG recommender system"),
    list(q = "conversational recommender agent"),
    list(q = "reasoning agent recommendation")
  )
  arxiv_records <- list()

  fetch_arxiv_with_retry <- function(url, max_retries = 3, timeout_sec = 60) {
    for (attempt in 1:max_retries) {
      tryCatch({
        cat("  [Attempt", attempt, "/", max_retries, "] fetching...\n")
        resp <- GET(url, timeout(timeout_sec))

        if (status_code(resp) == 200) {
          cat("  ✓ Success (HTTP 200)\n")
          return(resp)
        } else if (status_code(resp) == 503) {
          cat("  Service unavailable (HTTP 503). Waiting before retry...\n")
          if (attempt < max_retries) Sys.sleep(2 ^ attempt)  # exponential backoff
        } else if (status_code(resp) == 429) {
          cat("  Rate limited (HTTP 429). Waiting 30s before retry...\n")
          if (attempt < max_retries) Sys.sleep(30)
        } else {
          cat("  HTTP", status_code(resp), "returned. Skipping this query.\n")
          return(NULL)
        }
      }, error = function(e) {
        if (attempt < max_retries) {
          cat("  Error:", conditionMessage(e), "— Retrying in", 2 ^ attempt, "sec\n")
          Sys.sleep(2 ^ attempt)  # exponential backoff: 2, 4, 8 seconds
        } else {
          cat("  Error after", max_retries, "attempts:", conditionMessage(e), "\n")
        }
      })
    }
    return(NULL)
  }

  for (aq in arxiv_queries) {
    cat("  Query:", aq$q, "(", aq$cat, ")\n")
    
    q_encoded <- URLencode(aq$q, reserved = TRUE)
    url  <- sprintf(
      "http://export.arxiv.org/api/query?search_query=%%28ti:%%22%s%%22+OR+abs:%%22%s%%22%%29&start=0&max_results=200&sortBy=submittedDate&sortOrder=descending",
      q_encoded, q_encoded
    )

    resp <- fetch_arxiv_with_retry(url, max_retries = 3, timeout_sec = 60)

    if (!is.null(resp) && status_code(resp) == 200) {
      tryCatch({
        xml_text <- content(resp, "text", encoding = "UTF-8")
        
        entries <- regmatches(xml_text,
                              gregexpr("(?s)<entry>.*?</entry>", xml_text, perl = TRUE))[[1]]
        
        if (length(entries) > 0) {
          extract_one <- function(entry, tag) {
            m <- regmatches(entry,
                            regexpr(sprintf("(?s)<%s>.*?</%s>", tag, tag), entry, perl = TRUE))
            if (length(m) == 0) return(NA_character_)
            trimws(gsub(sprintf("</?%s>", tag), "", m))
          }
          
          n <- length(entries)
          arxiv_records[[aq$q]] <- data.frame(
            TI = sapply(entries, extract_one, tag = "title",     USE.NAMES = FALSE),
            AB = sapply(entries, extract_one, tag = "summary",   USE.NAMES = FALSE),
            DI = sapply(entries, extract_one, tag = "arxiv:doi", USE.NAMES = FALSE),
            PY = substr(sapply(entries, extract_one, tag = "published", USE.NAMES = FALSE), 1, 4),
            SO = rep("arXiv", n),
            DT = rep("Preprint", n),
            DE = rep(NA_character_, n),
            stringsAsFactors = FALSE
          )
          cat("  → Parsed", n, "records from this query\n")
        } else {
          cat("  → No entries found for this query\n")
        }
      }, error = function(e) cat("  Error parsing response:", conditionMessage(e), "\n"))
    } else {
      cat("  → Skipped due to earlier errors\n")
    }

    Sys.sleep(5)  # Respect arXiv API rate limit (wait 5s between requests)
  }

  if (length(arxiv_records) > 0) {
    arxiv_all <- do.call(rbind, arxiv_records)
    arxiv_all <- arxiv_all[!duplicated(tolower(trimws(arxiv_all$TI))), ]
    # Filter to 2021 onward
    arxiv_all <- arxiv_all[!is.na(arxiv_all$PY) & as.numeric(arxiv_all$PY) >= 2021, ]
    db_list[["arxiv"]] <- harmonise(arxiv_all, "arXiv")
    sources_used <- c(sources_used, "arXiv")
    cat("arXiv          :", nrow(arxiv_all), "records\n")
  } else {
    cat("arXiv          : 0 records retrieved\n")
  }
}, error = function(e) cat("arXiv failed:", conditionMessage(e), "\n"))


D_raw <- D   # snapshot before cleaning, for diagnostics
# =============================================================================
# STEP 2 — RECORD COUNT PER SOURCE (PRISMA: Identification)
# =============================================================================

cat("\n===== STEP 2: Records per source =====\n")
for (src in names(db_list)) {
  log_prisma(paste0("Records from ", db_list[[src]]$SOURCE_DB[1]), nrow(db_list[[src]]))
}

total_before_merge <- sum(sapply(db_list, nrow))
log_prisma("Total records before deduplication", total_before_merge,
           paste0("(", paste(sources_used, collapse = " + "), ")"))

# Reorder so arXiv is deduplicated FIRST (arXiv wins shared preprints)
preferred_order <- c("ieee","scopus", "wos","arxiv","openalex","semantic_scholar")
db_list <- db_list[c(intersect(preferred_order, names(db_list)),
                     setdiff(names(db_list), preferred_order))]

# =============================================================================
# STEP 3 — MERGE ALL SOURCES
# =============================================================================

cat("\n===== STEP 3: Merging all sources =====\n")

if (length(db_list) == 0) {
  stop("No records loaded. Check your export files and API connections.")
} else if (length(db_list) == 1) {
  D <- db_list[[1]]
} else {
  D <- do.call(rbind, db_list)
}

log_prisma("After merging all sources", nrow(D))



#--------------------------------------------

D_raw <- D   # snapshot before cleaning, for diagnostics

# =============================================================================
# STEP 4 — CLEANING PIPELINE
# =============================================================================

cat("\n===== STEP 4: Cleaning =====\n")

# 4a. Standardise text fields
D$TI <- trimws(D$TI)
D$AB <- trimws(D$AB)
D$DI <- tolower(trimws(D$DI))

# 4b. Remove missing abstracts
before <- nrow(D)
D <- D[!is.na(D$AB) & D$AB != "", ]
log_prisma("After removing missing abstracts", nrow(D),
           paste0("(removed ", before - nrow(D), ")"))

# 4c. Deduplicate — DOI first, then title
D_with_doi    <- D[!is.na(D$DI) & D$DI != "", ]
D_without_doi <- D[ is.na(D$DI) | D$DI == "", ]

D_with_doi    <- D_with_doi[!duplicated(D_with_doi$DI), ]
D_without_doi <- D_without_doi[!duplicated(tolower(D_without_doi$TI)), ]

# Also remove no-DOI records whose title matches a DOI record
D_without_doi <- D_without_doi[
  !tolower(D_without_doi$TI) %in% tolower(D_with_doi$TI), ]

D <- rbind(D_with_doi, D_without_doi)
log_prisma("After deduplication (DOI + title)", nrow(D))

# 4d. Remove non-article document types
if ("DT" %in% names(D)) {
  before <- nrow(D)
  exclude_types <- c("EDITORIAL", "NOTE", "LETTER", "BOOK REVIEW",
                     "CORRECTION", "RETRACTED", "ERRATUM", "NEWS",
                     "REFERENCE-ENTRY", "UNDEFINED")
  D <- D[is.na(D$DT) | !toupper(trimws(D$DT)) %in% exclude_types, ]
  log_prisma("After removing non-article types", nrow(D),
             paste0("(removed ", before - nrow(D), ")"))
}

# 4e. Year filter — 2021 onward (LLM/agent era)
D$PY <- as.numeric(D$PY)
before <- nrow(D)
D <- D[!is.na(D$PY) & D$PY >= 2021 & D$PY <= 2026, ]
log_prisma("After year filter (2021-2026)", nrow(D),
           paste0("(removed ", before - nrow(D), ")"))

# =============================================================================
# STEP 5 — KEYWORD TAGGING
# =============================================================================

cat("\n===== STEP 5: Keyword tagging =====\n")

D$text <- paste(
  ifelse(is.na(D$TI), "", D$TI),
  ifelse(is.na(D$AB), "", D$AB),
  ifelse(is.na(D$DE), "", D$DE)
)

axes <- list(
  
  rs_core = c(
    "recommender systems?", "recommendation systems?",
    "recommender agent", "recommendation agent",
    "recommender", "recommendation",
    "collaborative filtering", "content.based filtering",
    "hybrid recommendation", "matrix factorization",
    "knowledge.based recommendation"
  ),
  
  agentic = c(
    "agentic", "autonomous agent", "llm.powered agent",
    "decision.making agent", "agent.based", "multi.agent",
    "multi agent", "intelligent agent", "ai agent",
    "autonomous recommender", "agentic ai", "tool.use agent",
    "planning agent", "reasoning agent"
  ),
  
  technique = c(
    "large language model", "llm", "rag",
    "retrieval.augmented generation", "retrieval augmented generation",
    "markov decision process", "pomdp", "reinforcement learning",
    "transformer", "generative ai", "gpt", "chain.of.thought",
    "in.context learning", "fine.tuning", "prompt engineering"
  ),
  
  explainability = c(
    "explainable ai", "xai", "interpretable",
    "transparent recommendation", "explanation generation",
    "user explanation", "justification"
  )
)

for (a in names(axes)) {
  # each term matches in the singular or the plural
  pattern <- paste0("\\b(", paste(axes[[a]], collapse = "|"), ")s?\\b")
  D[[a]]  <- ifelse(str_detect(tolower(D$text), pattern), 1L, 0L)
}

cat("Keyword axis counts:\n")
print(colSums(D[, names(axes), drop = FALSE]))

# =============================================================================
# STEP 6 — AUTOMATIC SCREENING (produces CANDIDATE studies, not final includes)
# =============================================================================
# NOTE: keyword rules select CANDIDATES. Final inclusion requires the manual
# title/abstract screening done afterwards (see paper1_candidates.csv).
cat("\n===== STEP 6: Applying automatic screening criteria =====\n")

before <- nrow(D)
D_candidates <- D[
  D$rs_core  == 1 &
    D$agentic  == 1 &
    (D$technique == 1 | D$explainability == 1), ]

log_prisma("Excluded at automatic screening", before - nrow(D_candidates))
log_prisma("Candidates after automatic screening (RS + Agentic + Technical)",
           nrow(D_candidates))

# Add empty columns for the manual review stage
D_candidates$manual_decision <- ""   # fill with: include / exclude
D_candidates$exclusion_reason <- ""  # e.g. not_recsys / not_agentic / no_llm / survey_only
D_candidates$reviewer_notes   <- ""

# =============================================================================
# STEP 7 — PRISMA SUMMARY
# =============================================================================
cat("\n")
cat(strrep("=", 65), "\n")
cat("PRISMA FLOW SUMMARY — PAPER 1: Agentic Recommender Systems\n")
cat(strrep("=", 65), "\n")
cat(sprintf("  Databases searched        : %d\n", length(sources_used)))
cat(sprintf("  Sources                   : %s\n",
            paste(sources_used, collapse = ", ")))
cat(sprintf("  Records identified        : %d\n", total_before_merge))
cat(sprintf("  After deduplication       : %d\n", prisma[["After deduplication (DOI + title)"]]$n))
cat(sprintf("  After year filter         : %d\n", prisma[["After year filter (2021-2026)"]]$n))
cat(sprintf("  Excluded (auto screening) : %d\n", before - nrow(D_candidates)))
cat(sprintf("  CANDIDATES (pre-manual)   : %d\n", nrow(D_candidates)))
cat(strrep("=", 65), "\n")
cat("  NOTE: Candidates still require manual title/abstract screening\n")
cat("        before becoming final included studies.\n")
cat(strrep("=", 65), "\n")

# Source breakdown of candidate records
cat("\nCandidate records by source:\n")
print(table(D_candidates$SOURCE_DB))

# =============================================================================
# STEP 8 — EXPORT
# =============================================================================
write.csv(D,            "paper1_cleaned_pool.csv", row.names = FALSE)
write.csv(D_candidates, "paper1_candidates.csv",   row.names = FALSE)

# Save PRISMA numbers as a small report
prisma_report <- data.frame(
  Step  = names(prisma),
  Count = sapply(prisma, function(x) x$n),
  Note  = sapply(prisma, function(x) x$note)
)
write.csv(prisma_report, "paper1_prisma_numbers.csv", row.names = FALSE)

cat("\nFiles saved:\n")
cat("  paper1_cleaned_pool.csv    — full cleaned pool\n")
cat("  paper1_candidates.csv      — candidates for MANUAL screening (fill manual_decision)\n")
cat("  paper1_prisma_numbers.csv  — all PRISMA step counts\n")
cat(sprintf("\nDone! %d candidates ready for manual screening.\n", nrow(D_candidates)))

# =============================================================================
# STEP 9 — DIAGNOSTICS (run after the main pipeline)
# =============================================================================

cat("\n===== STEP 9: Diagnostics =====\n")

# --- 9a. Why is arXiv contributing 0 included papers? ---
# Look at arXiv records that ARE agentic + technical but FAIL rs_core.
# If several are clearly recsys papers using different wording,
# your rs_core keyword list is too narrow.
arxiv_near_miss <- D[
  D$SOURCE_DB == "arXiv" &
    D$agentic == 1 &
    D$technique == 1 &
    D$rs_core == 0, ]

cat(sprintf("\narXiv near-misses (agentic+technique but rs_core=0): %d\n",
            nrow(arxiv_near_miss)))
if (nrow(arxiv_near_miss) > 0) {
  cat("Sample of 10 titles to eyeball:\n")
  print(head(arxiv_near_miss$TI, 10))
}

# Also: how many arXiv records pass ALL criteria vs get lost where?
cat("\narXiv funnel:\n")
arxiv_pool <- D[D$SOURCE_DB == "arXiv", ]
cat(sprintf("  arXiv in cleaned pool        : %d\n", nrow(arxiv_pool)))
cat(sprintf("  arXiv rs_core=1              : %d\n", sum(arxiv_pool$rs_core == 1)))
cat(sprintf("  arXiv agentic=1             : %d\n", sum(arxiv_pool$agentic == 1)))
cat(sprintf("  arXiv passing all criteria  : %d\n",
            sum(arxiv_pool$rs_core == 1 & arxiv_pool$agentic == 1 &
                  (arxiv_pool$technique == 1 | arxiv_pool$explainability == 1))))

# --- 9b. Are the 565 dropped abstracts concentrated in one source? ---
# Re-derive the pre-abstract-drop set isn't possible here (D is already cleaned),
# so instead inspect the raw merged frame BEFORE cleaning.
# NOTE: this requires you to have kept the raw merge. If you didn't,
# add `D_raw <- D` right after STEP 3's merge, then re-run.
if (exists("D_raw")) {
  cat("\nMissing-abstract breakdown by source:\n")
  missing_ab <- D_raw[is.na(D_raw$AB) | trimws(D_raw$AB) == "", ]
  print(table(missing_ab$SOURCE_DB))
  cat("\nAs proportion of each source's records:\n")
  all_src <- table(D_raw$SOURCE_DB)
  miss_src <- table(factor(missing_ab$SOURCE_DB, levels = names(all_src)))
  prop <- round(miss_src / all_src * 100, 1)
  print(prop)
} else {
  cat("\n[9b skipped] Add `D_raw <- D` right after the STEP 3 merge,\n")
  cat("    then re-run to see missing-abstract breakdown by source.\n")
}