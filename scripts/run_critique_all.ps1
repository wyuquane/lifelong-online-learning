# Stage-2 critique matrix.
#
# Every run is tracked with W&B in OFFLINE mode: the run metadata and metrics
# are written under .\wandb\offline-run-*, but nothing is uploaded.  To inspect
# a run, open its local directory or run `wandb sync` manually (not part of this
# script).  Local JSON copies live under .\results\critique.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts/run_critique_all.ps1
#   powershell -ExecutionPolicy Bypass -File scripts/run_critique_all.ps1 -Quick

param(
    [switch]$Quick,
    [switch]$NoWandb
)

$ErrorActionPreference = "Stop"
$env:WANDB_MODE = "offline"
$wandbArgs = @()
if ($NoWandb) { $wandbArgs = @("--no-wandb") }

function Invoke-Critique {
    param([string]$Name, [string[]]$Arguments)
    Write-Host "`n=== $Name ==="
    python scripts/run_critique.py @Arguments @wandbArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Experiment $Name failed with exit code $LASTEXITCODE"
    }
}

$seeds = if ($Quick) { "0" } else { "0-9" }
$diagSeeds = if ($Quick) { "0" } else { "0-4" }
$tasks = if ($Quick) { "20" } else { "50" }

Invoke-Critique "E9 surrogate vs deployed" @(
    "e9", "--datasets", "syn1,syn2,syn3,syn4", "--seeds", $seeds,
    "--tasks", $tasks, "--meta-losses", "squared,hinge", "--bounds"
)

Invoke-Critique "E9 confidence bins" @(
    "e9-confidence", "--datasets", "syn1,syn2", "--seeds", $seeds,
    "--tasks", $tasks, "--meta-losses", "squared,hinge"
)

Invoke-Critique "E10 horizon" @(
    "e10-horizon", "--datasets", "syn1,syn3", "--seeds", $diagSeeds,
    "--tasks", $tasks, "--scales", "0.25,0.5,1,2,4",
    "--meta-losses", "squared,hinge"
)

Invoke-Critique "E10 theorem faithful" @(
    "e10-theorem", "--datasets", "syn1,syn3", "--seeds", $seeds,
    "--tasks", $tasks, "--radii", "1,2,5,10,25,45", "--bounds"
)

Invoke-Critique "E10 factorial" @(
    "e10-factorial", "--datasets", "syn1", "--seeds", $seeds, "--tasks", $tasks
)

Invoke-Critique "E10 R sweep" @(
    "e10-rsweep", "--datasets", "syn1", "--seeds", $seeds, "--tasks", $tasks,
    "--radii", "1,2,5,10,25,45"
)

Invoke-Critique "E11 cover diagnostics" @(
    "e11", "--datasets", "syn1,syn2", "--seeds", $diagSeeds,
    "--tasks", "50", "--taus", "0,0.1,0.3,1,3,10,20,30,50,70,100",
    "--restart-ablation", "--meta-losses", "squared,hinge", "--bounds"
)

Invoke-Critique "E11 timing" @(
    "e11", "--datasets", "syn1,syn2", "--seeds", $diagSeeds,
    "--tasks", "100", "--taus", "0,0.1,0.3,1,3,10,20,30,50,70,100",
    "--timing", "--meta-losses", "hinge"
)

Write-Host "`nAll stage-2 diagnostics finished."
