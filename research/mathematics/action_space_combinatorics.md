# Action Space Combinatorics and Infeasibility Soundness Proof
**Project:** Sec-CARE Research Extension  
**Date:** November 2026  
**Status:** Approved Mathematical Specification (Pre-Implementation)

---

## 1. Multi-Stage Planning Framework

Sec-CARE defines algorithmic recourse over a finite discrete horizon $K = 3$ corresponding to three sequential clinical encounter intervals:
- **Stage 0 ($k=0$):** Baseline evaluation (time $t = 0$).
- **Stage 1 ($k=1$):** Initial 12-week clinical follow-up.
- **Stage 2 ($k=2$):** Intermediate 24-week clinical follow-up.
- **Stage 3 ($k=3$):** Terminal 52-week annual review.

A 3-stage sequential recourse trajectory $\boldsymbol{\tau}$ is defined as an ordered sequence of stage-level multi-domain action vectors:
$$\boldsymbol{\tau} = \left(\mathbf{a}_1, \mathbf{a}_2, \mathbf{a}_3\right), \quad \text{where } \mathbf{a}_k = \left(a_{\text{life}, k}, a_{\text{lipid}, k}, a_{\text{BP}, k}, a_{\text{glyc}, k}\right)$$

---

## 2. Domain-by-Domain Combinatorial Derivations

### 2.1 Lifestyle Domain ($\mathcal{A}_{\text{life}}$)
- **State Representation:** Modeled as 3 independent binary modifications:
  1. $m_1 \in \{0, 1\}$: Dietary pattern optimization (DASH / Mediterranean).
  2. $m_2 \in \{0, 1\}$: Aerobic physical exercise ($\ge 150\text{ min/week}$).
  3. $m_3 \in \{0, 1\}$: Sodium restriction / smoking cessation.
- **Persistence Constraint:** Once an individual adopts a healthy lifestyle modification, clinical guidelines dictate that it is maintained or expanded ($m_{i, k} \le m_{i, k+1}$ for all $k \in \{1, 2\}$).
- **Combinatorial Proof:**
  For any single binary component $m_i$, a 3-stage sequence $(m_{i,1}, m_{i,2}, m_{i,3}) \in \{0, 1\}^3$ subject to $m_{i,1} \le m_{i,2} \le m_{i,3}$ is uniquely determined by selecting the transition point from 0 to 1 among $\{\text{Stage 1}, \text{Stage 2}, \text{Stage 3}, \text{Never}\}$.  
  This yields exactly **4 valid paths** for each component:
  $$\text{Paths}(m_i) = \{(0,0,0), (0,0,1), (0,1,1), (1,1,1)\} \implies |\text{Paths}(m_i)| = 4$$
- Because the three lifestyle components are modeled independently:
  $$N_{\text{life}} = |\text{Paths}(m_1)| \times |\text{Paths}(m_2)| \times |\text{Paths}(m_3)| = 4 \times 4 \times 4 = 4^3 = \mathbf{64} \text{ persistent sequences}$$

---

### 2.2 Lipid-Lowering Domain ($\mathcal{A}_{\text{lipid}}$)
- **State Representation:** Statin therapy in primary cardiovascular prevention is structured into 3 ordered therapeutic intensity tiers:
  - Tier 0: None (untreated baseline)
  - Tier 1: Moderate-intensity statin (Atorvastatin 10–20 mg or Rosuvastatin 10 mg)
  - Tier 2: High-intensity statin (Atorvastatin 40–80 mg or Rosuvastatin 20–40 mg)
- **Monotonicity Constraint:** Under standard primary prevention guidelines, statin de-escalation without documented adverse events (e.g. transaminitis $>3\times$ ULN, severe rhabdomyolysis) is impermissible ($0 \le s_1 \le s_2 \le s_3 \le 2$).
- **Combinatorial Proof:**
  Selecting weakly monotonic sequences of length $K=3$ from an alphabet of $L=3$ ordered tiers is given by the multiset coefficient (combinations with repetition):
  $$N_{\text{lipid}} = \binom{L + K - 1}{K} = \binom{3 + 3 - 1}{3} = \binom{5}{3} = \frac{5 \times 4 \times 3}{3 \times 2 \times 1} = \mathbf{10} \text{ monotonic sequences}$$
  The 10 sequences are explicitly:
  1. `(0, 0, 0)`
  2. `(0, 0, 1)`
  3. `(0, 0, 2)`
  4. `(0, 1, 1)`
  5. `(0, 1, 2)`
  6. `(0, 2, 2)`
  7. `(1, 1, 1)`
  8. `(1, 1, 2)`
  9. `(1, 2, 2)`
  10. `(2, 2, 2)`

---

### 2.3 Blood Pressure Stepped-Care Domain ($\mathcal{A}_{\text{BP}}$)
- **State Representation:** 16 discrete clinical states derived from the 2025 AHA/ACC stepped-care recommendations:
  - `0`: Untreated baseline (1 state)
  - Standard monotherapies: `A` (ACEi), `B` (ARB), `C` (CCB), `D` (Thiazide) (4 states)
  - Double-dose monotherapies: `A2`, `B2`, `C2`, `D2` (4 states)
  - Standard dual therapies: `AC`, `AD`, `BC`, `BD`, `CD` (5 states)
  - Standard triple therapies: `ACD`, `BCD` (2 states)
  Total = $1 + 4 + 4 + 5 + 2 = \mathbf{16}$ clinical states.
- **Stepped-Care Graph Traversal from Untreated Root `0`:**
  A treatment-naive patient starting at `0` can transition at Stage 1 to 10 reachable states: `0`, the 4 standard monotherapies, or the 5 standard dual therapies. Jumping directly to double-dose monotherapy or triple therapy is clinically unsafe at Stage 1.
  Summing the admissible 3-stage paths $(b_1, b_2, b_3)$ by Stage 1 choice $b_1$:
  - $b_1 = \text{'0'}$: yields **39 paths**
  - $b_1 = \text{'A'}$: yields **11 paths**
  - $b_1 = \text{'B'}$: yields **11 paths**
  - $b_1 = \text{'C'}$: yields **16 paths**
  - $b_1 = \text{'D'}$: yields **16 paths**
  - $b_1 = \text{'AC'}$: yields **3 paths**
  - $b_1 = \text{'AD'}$: yields **3 paths**
  - $b_1 = \text{'BC'}$: yields **3 paths**
  - $b_1 = \text{'BD'}$: yields **3 paths**
  - $b_1 = \text{'CD'}$: yields **5 paths**
  $$\text{Total Valid BP Sequences } N_{\text{BP}} = 39 + 11 + 11 + 16 + 16 + 3 + 3 + 3 + 3 + 5 = \mathbf{110} \text{ stepped-care sequences}$$

---

## 3. Joint Multi-Domain Search Spaces

### 3.1 Non-Diabetic Primary Prevention Cohort
In non-diabetic individuals (~85% of the primary prevention cohort), antidiabetic pharmacotherapy is clinically off-label and impermissible ($\mathcal{A}_{\text{glyc}} = \{\text{None}\}$, $|\mathcal{A}_{\text{glyc}}| = 1$).  
The exact size of the joint search space is:
$$\mathcal{N}_{\text{non-diabetic}} = N_{\text{life}} \times N_{\text{lipid}} \times N_{\text{BP}} \times N_{\text{glyc}} = 64 \times 10 \times 110 \times 1 = \mathbf{70,400} \text{ trajectories}$$

*(Formal Retraction Note: The heuristic bound of $\le 12,400$ stated in Phase 9.5 was an unverified conjecture that conflated stage-level options with 3-stage sequences. It is formally replaced by the mathematically proven bound of 70,400).*

---

### 3.2 Diabetic Primary Prevention Cohort Expansion
In patients with diagnosed Type 2 diabetes (`diabetes = 1` or HbA1c $\ge 6.5\%$), glycemic stepped care is activated under 2026 ADA guidelines:
- Tier 0: None / Lifestyle
- Tier 1: Metformin std dose
- Tier 2: Metformin + SGLT2i
- Tier 3: Metformin + GLP-1 RA

Under stepped glycemic escalation, there are exactly **6 valid monotonic sequences** of length 3:
1. `(None, None, None)`
2. `(None, None, Met)`
3. `(None, Met, Met)`
4. `(None, Met, Met+SGLT2i)`
5. `(None, Met, Met+GLP1RA)`
6. `(Met, Met, Met)`

Thus, the exact joint search space for an untreated diabetic patient is:
$$\mathcal{N}_{\text{diabetic}} = 64 \times 10 \times 110 \times 6 = \mathbf{422,400} \text{ trajectories}$$
This bound remains fully within finite exhaustive search capabilities ($< 5 \times 10^5$ nodes).

---

## 4. Patient-Specific Pruning Bounds

When patients present with active baseline medications or contraindications, the search space prunes deterministically via exact reachability on the restricted subgraph $G' \subset G$:

1. **Patient on Baseline ACEi Monotherapy ($b_0 = \text{'A'}$):**
   - Root node is fixed at `A`. Valid Stage 1 choices from `A` yield: `A` (11 paths), `A2` (7 paths), `AC` (3 paths), `AD` (3 paths) $\implies \mathbf{24} \text{ BP paths}$.
   - Pruned Joint Space: $64 \times 10 \times 24 = \mathbf{15,360} \text{ trajectories}$ (78.2% reduction).
2. **Patient on Baseline ACEi ($b_0 = \text{'A'}$) AND Moderate Statin ($s_0 = 1$):**
   - Admissible lipid paths starting from Tier 1: $\binom{2+3-1}{3} = \binom{4}{3} = \mathbf{4} \text{ paths}$ (`1-1-1`, `1-1-2`, `1-2-2`, `2-2-2`).
   - Pruned Joint Space: $64 \times 4 \times 24 = \mathbf{6,144} \text{ trajectories}$ (91.3% reduction).
3. **Hyperkalemia Restriction ($K^+ > 5.0\text{ mEq/L}$ with $\text{eGFR} \ge 30$):**
   - Classes `A` and `B` are contraindicated. Admissible BP states: `0, C, D, C2, D2, CD`.
   - Admissible BP paths starting from `0`: `0` (11 paths), `C` (6 paths), `D` (6 paths), `CD` (1 path) $\implies \mathbf{24} \text{ BP paths}$.
   - Pruned Joint Space: $64 \times 10 \times 24 = \mathbf{15,360} \text{ trajectories}$.
4. **Advanced CKD ($\text{eGFR} < 30$) — CLICK-Eligible Chlorthalidone vs. Thiazide Exclusion:**
   - **Case 4a (Stage 4 CKD $\text{eGFR } 15\text{ to } <30$ + Hyperkalemia + CLICK-Eligible Chlorthalidone `D`, loop $\le 200\text{ mg}$ furosemide eq.):** Identical subgraph to Hyperkalemia $\implies \mathbf{24} \text{ BP paths}$ ($\mathbf{15,360}$ joint paths).
   - **Case 4b (CKD Stage 5 $\text{eGFR} < 15$, High-Dose Loop $>200\text{ mg}$ furosemide eq., or Thiazide Excluded + Hyperkalemia):** Only `{0, C, C2}` remain $\implies$ `0` (4 paths), `C` (3 paths) = $\mathbf{7} \text{ BP paths}$; joint space = $64 \times 10 \times 7 = \mathbf{4,480} \text{ trajectories}$ ($\mathbf{448}$ with statin intolerance/gemfibrozil).
   - **Case 4c (CKD $\text{eGFR} < 30$ + $K^+ \le 5.0$ + Thiazide Excluded; RAS permitted w/ monitoring):** `0` (18), `A` (6), `B` (6), `C` (9), `AC` (1), `BC` (1) $\implies \mathbf{41} \text{ BP paths}$; joint space = $64 \times 10 \times 41 = \mathbf{26,240} \text{ trajectories}$.
5. **Conditional Hypertension Escalation Rules:**
   - **`R-ESCAL-STAGE2` (Stage 2 HTN $\ge 140/90$ or Risk $\ge 10\%$, no `0` at $k=1$):** $110 - 39 = \mathbf{71} \text{ BP paths}$ ($\mathbf{45,440}$ joint paths); with hyperkalemia ($K^+ > 5.0, \text{eGFR} \ge 30$): **13 BP paths** (`C`:6, `D`:6, `CD`:1 $\implies \mathbf{8,320}$ joint paths).
   - **`R-ESCAL-COMBO` ($\text{SBP}_0 \ge 160$ or $> \text{Target}+20$, dual combo at $k=1$):** `AC`(3), `AD`(3), `BC`(3), `BD`(3), `CD`(5) = **17 BP paths** ($\mathbf{10,880}$ joint paths).
6. **Domain-Specific Non-BP Refinements (`C-MET-CKD`, `C-BB-ASTHMA`, `DDI-STAT-FIB`):**
   - *BP Graph Unchanged:* None of these three rules alter the 16-state BP graph edges or the existing BP counts (`110`, `24`, `7`, `41`, `71`, `13`, `17`).
   - *Lipid Domain (`DDI-STAT-GEM` vs. `R-STAT-FENO`):* Gemfibrozil (`DDI-STAT-GEM`) disables statins ($N_{\text{lipid}} = 1 \implies 64 \times 1 \times 110 = \mathbf{7,040}$ baseline paths; $\mathbf{1,536}$ with hyperkalemia). Fenofibrate caution restricting Tier 2 high-intensity statins (`R-STAT-FENO`) limits lipid tiers to `{0, 1}` ($\binom{2+3-1}{3} = \mathbf{4}$ paths $\implies 64 \times 4 \times 110 = \mathbf{28,160}$ paths).
   - *Diabetic Glycemic Domain (`C-MET-CKD`):* Under the baseline 6-path Metformin-first menu, `eGFR < 30` (or initiation blocked at `eGFR 30–45` in Metformin-naive patients) removes all 5 Metformin-containing sequences, leaving $N_{\text{glyc}} = 1$ (`None, None, None`, i.e., **70,400** total non-BP-pruned paths before non-Metformin SGLT2i/GLP-1 RA first-line organ-protective expansion per 2026 ADA). Continuation on baseline Metformin at `eGFR 30–45` (`R-MET-CKD-CONT`) retains Metformin continuation sequences pending benefit–risk reassessment.

---

## 5. Clingo-Python Isomorphism and Soundness of Infeasibility

To guarantee that symbolic certification in Clingo (`rules_temporal.lp`) and heuristic search in Python evaluate the exact same action space:
1. **Identical Transition Tables:** Both systems consume identical transition adjacency relations (`valid_bp_transition/2`, `valid_lipid_transition/2`, `valid_life_transition/2`).
2. **Exhaustive Propositional Refutation:** Clingo instantiates choice rules `1 { action(P, K, A) : domain(A) } 1` and uses CDCL (Conflict-Driven Clause Learning) under stable model semantics.
3. **Soundness Guarantee:** When Clingo returns `UNSAT`, it mathematically certifies that not one of the 70,400 trajectories (or patient-specific pruned subset) can satisfy the risk reduction target and clinical safety bounds.
