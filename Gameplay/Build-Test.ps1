param([switch]$FranchiseCandidate,[switch]$DepthChartRelease,[switch]$SkipStartupVideos,[switch]$FranchiseHistory,[switch]$FranchiseSimTrace,[switch]$FinanceCandidate,[switch]$QbCurveTrial,[switch]$VetAllCurveTrial,[switch]$TeamRatingTrial,[switch]$EditPlayerTrial,[switch]$TendencyTrial,[switch]$PlayerAwardsTrial,[switch]$CombinedDisplayTrial,[switch]$SimPaceTrial,[switch]$SimPassTrial,[switch]$SimEfficiencyTrial,[switch]$SimKickingTrial,[switch]$SimDecisionTrial,[switch]$CoachPersonalityTrial,[switch]$SimThirdDownTrial,[switch]$SimDownPassTrial,[switch]$SimFieldPassTrial,[switch]$SimLongPassTrial,[switch]$SimDriveDecisionTrial,[switch]$SimCoachAggressionTrial,[switch]$SimLateDownTrial,[switch]$Release)
$ErrorActionPreference='Stop'
if($Release){
    if($FranchiseSimTrace -or $QbCurveTrial -or $VetAllCurveTrial){throw 'Release cannot include diagnostic or experimental salary hooks.'}
    $FranchiseCandidate=$true
    $DepthChartRelease=$true
    $SkipStartupVideos=$true
    $FranchiseHistory=$true
    $FinanceCandidate=$true
    $TeamRatingTrial=$true
    $EditPlayerTrial=$true
    $TendencyTrial=$true
    $PlayerAwardsTrial=$true
    $CombinedDisplayTrial=$true
    $SimPaceTrial=$true
    $SimPassTrial=$true
    $SimEfficiencyTrial=$true
    $SimKickingTrial=$true
    $SimDecisionTrial=$true
    $CoachPersonalityTrial=$true
    $SimThirdDownTrial=$true
    $SimDownPassTrial=$true
    $SimFieldPassTrial=$true
    $SimLongPassTrial=$true
    $SimDriveDecisionTrial=$true
    $SimCoachAggressionTrial=$true
    $SimLateDownTrial=$true
}
$root=Split-Path -Parent $PSScriptRoot
$display=Join-Path $root 'Borderless Window\Native Display'
$detours=Join-Path $root 'Borderless Window\Build Inputs\Detours401'
if($env:MADDEN_DETOURS_ROOT){$detours=$env:MADDEN_DETOURS_ROOT}
if(!(Test-Path -LiteralPath "$detours\lib.X86\detours.lib")){throw 'Build pinned x86 Detours using the Native Display build first.'}
if((& git -c "safe.directory=$($detours.Replace('\','/'))" -C $detours rev-parse HEAD) -ne 'e4bfd6b03e50de46b47abfbd1e46b384f0c5f833'){throw 'Unexpected Detours source version.'}
$vs=& (Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe') -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if(!$vs){throw 'Visual Studio x86/x64 C++ build tools not found.'}
if($DepthChartRelease -and !$FranchiseCandidate){throw 'Depth chart release requires the verified franchise runtime.'}
$out=Join-Path $PSScriptRoot 'Build Output\RuntimeTest'
$franchiseSources=''
if($FranchiseCandidate) {
    $out=Join-Path $PSScriptRoot 'Build Output\FranchiseCandidate'
    $franchiseSources='/DMADDEN_FRANCHISE_CANDIDATE "' + (Join-Path $root 'Franchise\Schedule\Source\FranchiseRuntime.cpp') + '"'
}
if($DepthChartRelease) {
    $out=Join-Path $PSScriptRoot 'Build Output\FranchiseDepthChartRelease'
    $franchiseSources+=' /DMADDEN_DEPTH_CHART_RELEASE "'+(Join-Path $root 'Franchise\Depth Chart\Source\PregameDepthChart.cpp')+'"'
}
if($SkipStartupVideos) {
    if(!$DepthChartRelease){throw 'Use the full verified franchise runtime as the startup mod baseline.'}
    $out=Join-Path $PSScriptRoot 'Build Output\StartupVideoTest'
    $franchiseSources+=' /DMADDEN_STARTUP_VIDEO_SKIP "'+(Join-Path $root 'Startup Videos\Source\StartupVideos.cpp')+'"'
}
$historyOptions=''
$historyTests=''
$dllName='Gameplay.dll'
$defFile=Join-Path $PSScriptRoot 'Runtime\Gameplay.def'
if($CombinedDisplayTrial -and (!$FinanceCandidate -or !$PlayerAwardsTrial -or $FranchiseSimTrace)){throw 'Combined display requires complete verified runtime, without diagnostic simulation tracing.'}
if($FranchiseHistory){
    if(!$SkipStartupVideos){throw 'Franchise History requires the complete installer gameplay profile.'}
    $history=Join-Path $root 'Franchise\History'
    $out=Join-Path $PSScriptRoot 'Build Output\FranchiseHistory'
}
if($FranchiseSimTrace){
    if(!$FranchiseHistory){throw 'Simulator tracing requires the complete installer gameplay profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimulatorTrace'
    $franchiseSources+=' /DMADDEN_FRANCHISE_SIM_TRACE "'+(Join-Path $root 'Franchise\Simulator\Source\NativeTrace.cpp')+'"'
}
$financeTests=''
if($FinanceCandidate){
    if(!$FranchiseHistory -or $FranchiseSimTrace){throw 'Finance candidate requires the complete release gameplay profile without simulator tracing.'}
    $finance=Join-Path $root 'Franchise\Budgets\Source'
    $financeTestsRoot=Join-Path $root 'Franchise\Budgets\Tests'
    $salaryTrial=Join-Path $root 'Franchise\Budgets\Research\Salary Curve'
    $out=Join-Path $PSScriptRoot 'Build Output\FinanceCandidate'
    $franchiseSources+=' /DMADDEN_FINANCE_CANDIDATE /DMADDEN_OWNER_CASH_TRIAL /DMADDEN_OWNER_REVENUE_TRIAL "'+$finance+'\OwnerCashTrial.cpp" "'+$finance+'\OwnerRevenueTrial.cpp"'
    $financeTests='cl /nologo /std:c++17 /W4 /WX /MT "'+$financeTestsRoot+'\OwnerCashTests.cpp" /Fe:OwnerCashTests.exe && OwnerCashTests.exe || exit /b 1'
}
$curveTests=''
if($QbCurveTrial -and $VetAllCurveTrial){throw "Choose only one curve trial."}
if($QbCurveTrial -or $VetAllCurveTrial){
    if(!$FinanceCandidate){throw 'QB curve trial requires the complete finance runtime.'}
    $out=Join-Path $PSScriptRoot 'Build Output\QbCurveTrial'
    $franchiseSources+=' /DMADDEN_QB_CURVE_TRIAL "'+$salaryTrial+'\QbAskCurveTrial.cpp"'
    $curveTests='cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$salaryTrial+'\QbAskCurveTests.cpp" /Fe:QbAskCurveTests.exe && QbAskCurveTests.exe || exit /b 1'
}
if($VetAllCurveTrial){
    $out=Join-Path $PSScriptRoot 'Build Output\VetAllCurveTrial'
    $franchiseSources+=' /DMADDEN_VET_ALL_CURVE_TRIAL'
    $curveTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$salaryTrial+'\VetAllCurveTests.cpp" /Fe:VetAllCurveTests.exe && VetAllCurveTests.exe || exit /b 1'
}
$teamTests=''
if($TeamRatingTrial) {
    if(!$FinanceCandidate -or $QbCurveTrial -or $VetAllCurveTrial){throw 'Team rating trial requires the complete native finance profile without salary curve hooks.'}
    $out=Join-Path $PSScriptRoot 'Build Output\TeamRatingTrial'
    $team=Join-Path $root 'Franchise\Depth Chart'
    $franchiseSources+=' /DMADDEN_TEAM_RATING_TRIAL "'+$team+'\Source\TeamRatingTrial.cpp"'
    $teamTests='cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$team+'\Tests\TeamRatingTests.cpp" /Fe:TeamRatingTests.exe && TeamRatingTests.exe || exit /b 1'
    $teamTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$PSScriptRoot+'\Runtime\FinanceTemplateGuardTests.cpp" advapi32.lib /Fe:FinanceTemplateGuardTests.exe || exit /b 1'
}
$editTests=''
if($EditPlayerTrial) {
    if(!$FinanceCandidate -or !$SkipStartupVideos){throw 'Edit Player trial requires the combined verified test runtime.'}
    $edit=Join-Path $root 'Franchise\Edit Player'
    $editLocal=Join-Path $root 'Franchise\Edit Player\Build Output'
    $stockUi=Join-Path $root 'Borderless Window\Game\data0\UIS_GRP_ALL.dat'
    & python -B "$edit\Tools\build-flow.py" $stockUi
    if($LASTEXITCODE -ne 0){throw 'Stock editor scene verification failed'}
    if(!$TeamRatingTrial){$out=Join-Path $PSScriptRoot 'Build Output\EditPlayerTrial'}
    $franchiseSources+=' /DMADDEN_EDIT_PLAYER_PRODUCTION /I"'+$editLocal+'" "'+$edit+'\Source\MappedEditPreview.cpp" "'+$edit+'\Source\MappedEditTrace.cpp" user32.lib'
    $editTests='cl /nologo /std:c++17 /W4 /WX /MT "'+$edit+'\Tests\MappedEditsTests.cpp" /Fe:MappedEditsTests.exe && MappedEditsTests.exe || exit /b 1'
}
$tendencyTests=''
if($TendencyTrial) {
    if(!$EditPlayerTrial -or !$TeamRatingTrial -or !$FinanceCandidate){throw 'Tendency trial requires the complete combined test profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\TendencyTrial'
    & python -B (Join-Path $root 'Rosters\tendency_calibration.py') $out
    if($LASTEXITCODE -ne 0){throw 'Tendency model generation failed'}
    $franchiseSources+=' /DMADDEN_TENDENCY_TRIAL /I"'+$out+'" "'+$PSScriptRoot+'\Runtime\TendencyTrial.cpp"'
    $tendencyTests='cl /nologo /std:c++17 /W4 /WX /MT /I"'+$out+'" "'+$PSScriptRoot+'\Runtime\TendencyTests.cpp" /Fe:TendencyTests.exe && TendencyTests.exe || exit /b 1'
}
if($PlayerAwardsTrial) {
    if(!$TendencyTrial -or !$FranchiseHistory){throw 'Player awards trial requires the full tendency/history profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\PlayerAwardsTrial'
    if($CombinedDisplayTrial){$out=Join-Path $PSScriptRoot 'Build Output\CombinedDisplayTrial'}
    $franchiseSources+=' /DMADDEN_PLAYER_AWARDS_TRIAL /I"'+$out+'"'
    if($CombinedDisplayTrial){
        $dllName='MaddenMods.dll'
        $defFile=Join-Path $PSScriptRoot 'Runtime\MaddenMods.def'
        $franchiseSources+=' /DMADDEN_COMBINED_RUNTIME "'+$display+'\MaddenDisplay.cpp" "'+$PSScriptRoot+'\Runtime\ModLaunch.cpp" user32.lib ole32.lib windowscodecs.lib'
    }
}
$paceTests=''
if($SimPaceTrial) {
    if(!$CombinedDisplayTrial){throw 'Sim pace trial requires the complete combined runtime profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimPaceTrial'
    $pace=Join-Path $root 'Franchise\Sim Stats'
    $franchiseSources+=' /DMADDEN_SIM_PACE_TRIAL "'+$pace+'\Source\PaceTrial.cpp"'
    $paceTests='cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\PaceTests.cpp" /Fe:PaceTests.exe && PaceTests.exe || exit /b 1'
}
if($SimPassTrial) {
    if(!$SimPaceTrial){throw 'Sim passing trial requires the verified pace candidate.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimPassTrial'
    $franchiseSources+=' /DMADDEN_SIM_PASS_TRIAL "'+$pace+'\Source\PassingTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\PassingTests.cpp" /Fe:PassingTests.exe && PassingTests.exe || exit /b 1'
}
if($SimEfficiencyTrial) {
    if(!$SimPassTrial){throw 'Sim efficiency trial requires the previously verified passing and pace candidate.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimEfficiencyTrial'
    $franchiseSources+=' /DMADDEN_SIM_EFFICIENCY_TRIAL "'+$pace+'\Source\EfficiencyTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\EfficiencyTests.cpp" /Fe:EfficiencyTests.exe && EfficiencyTests.exe || exit /b 1'
}
if($SimKickingTrial) {
    if(!$SimEfficiencyTrial){throw 'Sim kicking trial requires the efficiency candidate.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimKickingTrial'
    $franchiseSources+=' /DMADDEN_SIM_KICKING_TRIAL "'+$pace+'\Source\KickingTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\KickingTests.cpp" /Fe:KickingTests.exe && KickingTests.exe || exit /b 1'
}
if($SimDecisionTrial) {
    if(!$SimKickingTrial){throw 'Sim decision trial requires the kicking candidate.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimDecisionTrial'
    $franchiseSources+=' /DMADDEN_SIM_DECISION_TRIAL "'+$pace+'\Source\DecisionTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\DecisionTests.cpp" /Fe:DecisionTests.exe && DecisionTests.exe || exit /b 1'
}
if($CoachPersonalityTrial) {
    if(!$SimDecisionTrial){throw 'Coach personality trial requires the complete simulation test profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\CoachPersonalityTrial'
    $franchiseSources+=' /DMADDEN_COACH_PERSONALITY_TRIAL "'+$pace+'\Source\CoachPersonalityTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\CoachPersonalityTests.cpp" /Fe:CoachPersonalityTests.exe && CoachPersonalityTests.exe || exit /b 1'
}
if($SimThirdDownTrial) {
    if(!$CoachPersonalityTrial){throw 'Third-down trial requires the complete coach and simulation profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimThirdDownTrial'
    $franchiseSources+=' /DMADDEN_SIM_THIRD_DOWN_TRIAL'
}
if($SimDownPassTrial) {
    if(!$SimThirdDownTrial){throw 'Down-specific passing requires the complete third-down test profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimDownPassTrial'
    $franchiseSources+=' /DMADDEN_SIM_DOWN_PASS_TRIAL'
}
if($SimFieldPassTrial) {
    if(!$SimDownPassTrial){throw 'Field-position passing requires the complete down-specific passing profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimFieldPassTrial'
    $franchiseSources+=' /DMADDEN_SIM_FIELD_PASS_TRIAL'
}
if($SimLongPassTrial) {
    if(!$SimFieldPassTrial){throw 'Long-pass trial requires the full field-position passing profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimLongPassTrial'
    $franchiseSources+=' /DMADDEN_SIM_LONG_PASS_TRIAL'
}
if($SimDriveDecisionTrial) {
    if(!$SimLongPassTrial){throw 'Drive decision trial requires the full long passing profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimDriveDecisionTrial'
    $franchiseSources+=' /DMADDEN_SIM_DRIVE_DECISION_TRIAL'
    $paceTests=$paceTests.Replace('/O2 /MT "'+$pace+'\Tests\DecisionTests.cpp','/O2 /MT /DMADDEN_SIM_DRIVE_DECISION_TRIAL "'+$pace+'\Tests\DecisionTests.cpp')
}
if($SimCoachAggressionTrial) {
    if(!$SimDriveDecisionTrial){throw 'Coach aggression requires the full drive decision profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimCoachAggressionTrial'
    $franchiseSources+=' /DMADDEN_SIM_COACH_AGGRESSION_TRIAL'
}
if($SimLateDownTrial) {
    if(!$SimCoachAggressionTrial){throw 'Late-down trial requires the full coach aggression simulation profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimLateDownTrial'
    $franchiseSources+=' /DMADDEN_SIM_LATE_DOWN_TRIAL'
}
New-Item -Path $out -ItemType Directory -Force | Out-Null
if($PlayerAwardsTrial) {
    & python -B "$history\Tools\generate_player_awards.py" "$out\PlayerAwardRows.inc"
    if($LASTEXITCODE -ne 0){throw 'Player awards baseline validation failed'}
    $tendencyTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /MT /I"'+$out+'" "'+$history+'\Tests\PlayerAwardTests.cpp" /Fe:PlayerAwardTests.exe && PlayerAwardTests.exe || exit /b 1'
}
if($FranchiseHistory){
    if($env:MADDEN_PYTHON){
        & $env:MADDEN_PYTHON -B "$history\Tools\generate_history.py" "$out\HistoryRows.inc"
    }else{
        & py -B "$history\Tools\generate_history.py" "$out\HistoryRows.inc"
    }
    if($LASTEXITCODE -ne 0){throw 'History baseline validation failed'}
    $historyOptions='/DMADDEN_FRANCHISE_HISTORY /I"'+$out+'" "'+$history+'\Source\FranchiseHistory.cpp"'
    $historyTests='cl /nologo /std:c++17 /W4 /WX /MT /I"'+$out+'" "'+$history+'\Tests\HistoryTests.cpp" /Fe:HistoryTests.exe && HistoryTests.exe || exit /b 1'
}
$runner=@"
@echo off
call "$vs\VC\Auxiliary\Build\vcvars32.bat" || exit /b 1
pushd "$out" || exit /b 1
cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /LD /I"$detours\include" "$PSScriptRoot\Runtime\Gameplay.cpp" "$PSScriptRoot\Runtime\Configuration.cpp" "$PSScriptRoot\Runtime\Diagnostics.cpp" "$PSScriptRoot\Runtime\GameVersion.cpp" "$PSScriptRoot\Runtime\ModuleRegistry.cpp" "$PSScriptRoot\Kickoff\KickoffTee.cpp" "$PSScriptRoot\Touchbacks\KickoffTouchback.cpp" "$PSScriptRoot\Overtime\Overtime.cpp" $franchiseSources $historyOptions advapi32.lib "$detours\lib.X86\detours.lib" /link /DEF:"$defFile" /OUT:"$dllName" || exit /b 1
$financeTests
$curveTests
$teamTests
$editTests
$tendencyTests
$paceTests
if "$CombinedDisplayTrial"=="True" (
 if not exist log-fixtures mkdir log-fixtures
 cl /nologo /std:c++17 /W4 /WX /MT /EHsc /DMADDEN_COMBINED_RUNTIME "$PSScriptRoot\Runtime\UnifiedLogTests.cpp" "$PSScriptRoot\Runtime\Diagnostics.cpp" /Fe:log-fixtures\UnifiedLogTests.exe || exit /b 1
 log-fixtures\UnifiedLogTests.exe || exit /b 1
)
if "$FinanceCandidate"=="True" goto sharedTests
if "$FranchiseSimTrace"=="True" goto sharedTests
cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /LD /I"$detours\include" "$display\MaddenDisplay.cpp" user32.lib ole32.lib windowscodecs.lib "$detours\lib.X86\detours.lib" /link /DEF:"$display\MaddenDisplay.def" /OUT:d3d9.dll || exit /b 1
:sharedTests
cl /nologo /std:c++17 /W4 /MT /EHsc "$PSScriptRoot\Runtime\RulesTests.cpp" /Fe:RulesTests.exe || exit /b 1
RulesTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /MT /EHsc "$PSScriptRoot\Overtime\OvertimeRulesTests.cpp" /Fe:OvertimeRulesTests.exe || exit /b 1
OvertimeRulesTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc /I"$detours\include" "$PSScriptRoot\Overtime\PlaycallingHookTests.cpp" "$PSScriptRoot\Runtime\Configuration.cpp" "$detours\lib.X86\detours.lib" /Fe:PlaycallingHookTests.exe || exit /b 1
PlaycallingHookTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /MT /EHsc "$root\Controller Config\Display Runtime\PlayCallCacheTests.cpp" /Fe:PlayCallCacheTests.exe || exit /b 1
PlayCallCacheTests.exe || exit /b 1
if not exist fixtures mkdir fixtures
cl /nologo /std:c++17 /W4 /MT /EHsc "$PSScriptRoot\Runtime\RuntimeTests.cpp" "$PSScriptRoot\Runtime\Configuration.cpp" "$PSScriptRoot\Runtime\Diagnostics.cpp" "$PSScriptRoot\Runtime\GameVersion.cpp" "$PSScriptRoot\Runtime\ModuleRegistry.cpp" advapi32.lib /Fe:fixtures\RuntimeTests.exe || exit /b 1
fixtures\RuntimeTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "$root\Franchise\Depth Chart\Tests\ChartTransactionTests.cpp" /Fe:ChartTransactionTests.exe || exit /b 1
ChartTransactionTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "$root\Startup Videos\Tests\BootCallsTests.cpp" /Fe:BootCallsTests.exe || exit /b 1
BootCallsTests.exe || exit /b 1
$historyTests
:verifyGameplay
dumpbin /exports "$dllName" > Gameplay.exports.txt || exit /b 1
"@
$runner | Set-Content -LiteralPath "$out\compile.cmd" -Encoding Ascii
& "$out\compile.cmd"
if($LASTEXITCODE -ne 0){throw "Native build failed, exit $LASTEXITCODE"}
if(!(Select-String -LiteralPath "$out\Gameplay.exports.txt" -Pattern '\bMaddenGameplayTickV1\b')){throw 'Missing versioned gameplay export'}
if($FranchiseSimTrace -or $FinanceCandidate){Get-FileHash -LiteralPath "$out\$dllName" | Format-List} else {Get-FileHash -LiteralPath "$out\Gameplay.dll","$out\d3d9.dll" | Format-List}
