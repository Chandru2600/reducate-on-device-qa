# University Scoring Methodology — Research-Based AI-Enabled Campus Fit Assessment

> **Important disclaimer:** This list is a **research-based fit assessment** built strictly from publicly available, verifiable sources accessed on **2026-12-27**. It is **not** a confirmed sales pipeline, and no score implies that any university has purchased, committed to, or publicly expressed a need for Reducate.ai / Planto.ai unless an explicit public source says so.

## 1. Universe Selection

We selected **25 private / deemed-to-be universities in India** spanning engineering-focused, multidisciplinary, and liberal-arts/computing institutions across North, South, East, and West India. Public institutions (IITs, NITs, central/state government universities) are excluded.

## 2. Features, Scales, Weights, and Evidence Rules

Each feature is scored on a **0–5 integer scale** and combined into a **0–100 weighted total score**:

$$\text{Total Score} = 100 \times \sum_{i=1}^{5} w_i \cdot \frac{s_i}{5}$$

| Feature | Weight ($w_i$) | Why It Matters for an AI-Enabled Campus | What Counts as Verifiable Evidence |
|---|---|---|---|
| **1. AI / Data Science Academic Programs** | 25% | Dedicated AI/DS schools, departments, and degree tracks signal faculty readiness, student demand, and curriculum appetite for campus AI tools. | Official university school, department, or degree catalog pages. |
| **2. Computing / AI Infrastructure & Labs** | 20% | Documented AI/ML labs, GPU systems, or research centres indicate technical readiness to host or pilot local/on-prem AI infrastructure. | Official lab, research centre, or infrastructure announcement pages. |
| **3. Institutional Standing & Research Capacity** | 20% | National accreditation and NIRF/IoE standing serve as proxies for governance maturity, research activity, and pilot evaluation capacity. *(Caveat: ranking is NOT proof of product fit.)* | Official **NIRF 2025** rankings (`nirfindia.org`), **NAAC** grades, or **IoE** disclosures. |
| **4. Industry Partnerships & Innovation Ecosystem** | 20% | Active incubators (TBI/AIC/Hatchery/Venture Lab) and named tech partnerships show openness to external pilots, PoCs, and applied innovation. | Official incubator pages, CoE pages, or partnership announcements. |
| **5. Career / Placement & Scale Readiness** | 15% | Larger, formally supported campuses offer broader deployment impact and structured career-services stakeholders for student-facing AI assistants. | Official university About/facts pages, NIRF submissions, or official career/placement pages. |

### 0–5 Scoring Anchors

- **AI / DS Programs (25%):** `0` = Not found; `1` = Electives/minor only; `2` = 1 dedicated UG or PG program; `3` = Dedicated UG + PG programs; `4` = Multiple AI/DS/ML programs across levels or dedicated department; `5` = Dedicated School/Centre of AI or DS with UG, PG, and PhD/research tracks.
- **Computing / AI Infrastructure & Labs (20%):** `0` = Not found; `1` = General computing labs only; `2` = Named AI/DS/ML lab; `3` = Specialized AI lab / research centre / edge kits; `4` = Multiple dedicated AI/DS labs + research centre or named GPU/HPC platform; `5` = Documented flagship GPU/supercomputing system (e.g., NVIDIA DGX/Petaflops) plus multiple AI research centres.
- **Institutional Standing & Research Capacity (20%):** `0` = Not found / unverified; `1` = Basic recognition or management-only rank; `2` = NIRF 151–200 (Univ/Engg) or NAAC A; `3` = NIRF 51–100 or NAAC A+; `4` = NIRF 26–50 or NAAC A++ (with strong Univ/Engg standing); `5` = Top 25 NIRF University/Engineering AND NAAC A++ or IoE status.
- **Industry Partnerships & Innovation Ecosystem (20%):** `0` = Not found; `1` = Generic entrepreneurship cell; `2` = Single incubator or single industry tie-up; `3` = Active incubator (TBI/AIC/Venture Lab) OR multiple tech industry partnerships; `4` = Active incubator + named tech industry collaborations/CoEs; `5` = Major recognized TBI/AIC + multiple named global AI/tech partners or national AI CoE role.
- **Career / Placement & Scale Readiness (15%):** `0` = Not found; `1` = Career cell mentioned, scale unverified; `2` = Career office + smaller verified scale (<5,000 students) or unverified total enrollment; `3` = Formal career/placement office + ~5,000–15,000 students (or multi-program scale); `4` = Formal CDC/placement office + 15,000–30,000 verified students; `5` = Very large verified ecosystem (>30,000 students) + formal placement/career infrastructure.

### Missing-Evidence Policy

- If no credible public source confirms a feature during this research pass, its **value is explicitly recorded as `"Not found"` or `"Unverified"`**, and its score is set to **`0`** (conservative floor).
- A score of `0` means **lack of verified public evidence**, **not** proof that a university lacks the capability internally.
- An `evidence_completeness` column (e.g., `5/5`, `4/5`) shows how many features have direct public source URLs per row.
- Marketing claims (e.g., "India's #1", "100% placement") are **not** treated as verified fit; we record only verifiable structures, programs, named labs, official accreditations, and NIRF 2025 placements.
