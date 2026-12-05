# Poster experiments: E9 confidence/anatomy and E10 Shapley + ablation.
#
# Runs are local (--no-wandb).  After the report is generated, use
# `python scripts/log_critique_to_wandb.py` to create the offline aggregate
# runs; nothing is uploaded unless you explicitly sync them.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts/run_poster_experiments.ps1

$ErrorActionPreference = "Stop"

function Invoke-PosterRun {
    param([string]$Name, [string[]]$Arguments)
    Write-Host "`n=== $Name ==="
    python scripts/run_critique.py @Arguments --no-wandb
    if ($LASTEXITCODE -ne 0) {
        throw "Experiment $Name failed with exit code $LASTEXITCODE"
    }
}

Invoke-PosterRun "E9 confidence bins" @(
    "e9-confidence", "--datasets", "syn1,syn2", "--seeds", "0-9",
    "--tasks", "50", "--meta-losses", "squared,hinge"
)

# Refresh the E9 bound fields used by the anatomy chart.
Invoke-PosterRun "E9 anatomy refresh" @(
    "e9", "--datasets", "syn1,syn2", "--seeds", "0-9",
    "--tasks", "50", "--meta-losses", "squared,hinge", "--bounds"
)

Invoke-PosterRun "E10 factorial" @(
    "e10-factorial", "--datasets", "syn1", "--seeds", "0-9", "--tasks", "50"
)

Invoke-PosterRun "E10 R sweep" @(
    "e10-rsweep", "--datasets", "syn1", "--seeds", "0-9",
    "--tasks", "50", "--radii", "1,2,5,10,25,45"
)

python scripts/make_critique_report.py
Write-Host "`nPoster experiments finished."
