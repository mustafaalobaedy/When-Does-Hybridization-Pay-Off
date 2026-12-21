# When Does Hybridization Pay Off?

Code and data for the study **"When Does Hybridization Pay Off? An Empirical Analysis of Hybrid Metaheuristics"** (manuscript under review).

The study measures the effect of hybridization itself: nine hybrid metaheuristics, covering the four classes of Talbi's taxonomy, are compared with **their own parent algorithms** under identical budgets on the CEC 2017 benchmark suite (D = 10, 30, 50; 51 runs), the effect of the budget split between the components is examined at D = 10 and 30, and the analysis is repeated on a traveling salesman case study (TSPLIB).

| Parents | GA, DE, PSO, Nelder–Mead, L-SHADE, CMA-ES (IPOP) |
|---|---|
| Hybrids | GA-PSO, DEPSO, NM-PSO (LTH) · MA-GA, MA-DE, MA-LSHADE (LRH) · DE→NM, L-SHADE→CMA-ES (HRH) · Island GA/DE/PSO (HTH) |
| TSP | ACS, ILS (2-opt + double bridge), ACS+2-opt, ACS→ILS |
| Measures | hybridization advantage rate (HAR), hybridization loss rate (HLR), net hybridization gain (NHG) against the best parent |

## Repository layout
```
03_Code/src/       algorithms.py (all 15 algorithms), core.py (budget/checkpoints), experiment.py (one run),
                   cec17.py + cec17/ (CEC 2017 interface, code and data for D = 10, 30, 50),
                   stats.py (paired Wilcoxon signed-rank and rank-sum tests, Holm, Vargha-Delaney A12,
                   bootstrap intervals, Friedman), tsp.py + tsp/tsp_meta.c (TSP solvers), plotstyle.py
03_Code/scripts/   run_cec2017.py, run_tsp.py (experiments), analyze.py, analyze_ablation.py, analyze_tsp.py
                   (tables and figures), bibliometrics.py, fig_bibliometrics.py (OpenAlex analysis),
                   verify_cec17.py (benchmark check)
04_Data/           TSPLIB instances, OpenAlex bibliometric counts
05_Results/raw/    cec2017_main.csv, cec2017_ablation_rho.csv, tsp_main.csv; one CSV row per run:
                   final error and the error at 14 budget checkpoints
```

## Requirements and build
Python 3.10, a C/C++ compiler, and the packages in `requirements.txt`:
```
pip install -r requirements.txt
./build.sh            # compiles the CEC 2017 and TSP libraries and checks the benchmark optima
```

## Reproducing the experiments and the analysis
```
python3 03_Code/scripts/run_cec2017.py --runs 51 --out 05_Results/raw/cec2017_main.csv
python3 03_Code/scripts/run_tsp.py --out 05_Results/raw/tsp_main.csv
# budget-split study: MA-DE, MA-LSHADE, DE>NM and LSHADE>CMAES with rho = 0.05, 0.1, 0.4 (rho = 0.2 is the main run)
python3 03_Code/scripts/run_cec2017.py --runs 51 --dims 10 30 \
  --algs MA-DE@0.05 MA-DE@0.1 MA-DE@0.4 MA-LSHADE@0.05 MA-LSHADE@0.1 MA-LSHADE@0.4 \
         'DE>NM@0.05' 'DE>NM@0.1' 'DE>NM@0.4' 'LSHADE>CMAES@0.05' 'LSHADE>CMAES@0.1' 'LSHADE>CMAES@0.4' \
  --out 05_Results/raw/cec2017_ablation_rho.csv

python3 03_Code/scripts/analyze.py 05_Results/raw/cec2017_main.csv 05_Results/tables 06_Figures
python3 03_Code/scripts/analyze_ablation.py 05_Results/raw/cec2017_main.csv 05_Results/raw/cec2017_ablation_rho.csv 05_Results/tables 06_Figures
python3 03_Code/scripts/analyze_tsp.py 05_Results/raw/tsp_main.csv 05_Results/tables 06_Figures
python3 03_Code/scripts/fig_bibliometrics.py 04_Data/bibliometrics/openalex_counts.json 06_Figures
```
The raw results of the paper are included, so the analysis can be run without repeating the experiments (it does not need the compiled libraries). The experiments are resumable: tasks already present in the output CSV are skipped. All algorithms receive the same random seed for a given function, dimension and run (common random numbers), so the runs are paired; the hybrid-versus-parent comparisons therefore use the paired Wilcoxon signed-rank test, with the rank-sum test, split-run parent selection and comparisons with every parent written as robustness checks (`robustness.csv`).

## Credits
* CEC 2017 benchmark: official C++ code and data by Awad, Ali, Suganthan, Liang and Qu (fast-pow variant by V. Stanovov), from <https://github.com/P-N-Suganthan/CEC2017-BoundContrained>.
* CMA-ES: pycma by N. Hansen et al.
* TSPLIB: G. Reinelt (1991).

## Citation
Please cite the article (details will be added on publication) and this repository; the citation metadata are given in `CITATION.cff`.

## License
MIT (see `LICENSE`); third-party benchmark code and data remain under their original terms (see `NOTICE`).

## Author
Mustafa Muwafak Alobaedy
