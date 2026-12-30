param([switch]$FranchiseCandidate,[switch]$DepthChartRelease,[switch]$SkipStartupVideos,[switch]$FranchiseHistory,[switch]$FranchiseSimTrace,[switch]$FinanceCandidate,[switch]$QbCurveTrial,[switch]$VetAllCurveTrial,[switch]$TeamRatingTrial,[switch]$EditPlayerTrial,[switch]$TendencyTrial,[switch]$PlayerAwardsTrial,[switch]$CombinedDisplayTrial,[switch]$SimPaceTrial,[switch]$SimPassTrial,[switch]$SimEfficiencyTrial,[switch]$SimKickingTrial,[switch]$SimDecisionTrial,[switch]$CoachPersonalityTrial,[switch]$SimThirdDownTrial,[switch]$SimDownPassTrial,[switch]$SimFieldPassTrial,[switch]$SimLongPassTrial,[switch]$SimDriveDecisionTrial,[switch]$SimCoachAggressionTrial,[switch]$SimLateDownTrial,[switch]$SimPlayerAllocationTrial,[switch]$KickoffPersonnelTrial,[switch]$FullbackUiTrial,[switch]$FullbackSimTrial,[switch]$FullbackDraftTrial,[switch]$SpecialistRosterTrial,[switch]$RookieScaleTrial,[switch]$Release,[switch]$MarketPriorityTrial,[switch]$MarketDeadlineTrial,[switch]$ReplacementProgressionTrial,[switch]$SimPositionBalanceTrial,[string]$ReleaseOutputName)
if($MarketDeadlineTrial){$MarketPriorityTrial=$true}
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
    $SimPlayerAllocationTrial=$true
    $SpecialistRosterTrial=$true
    $RookieScaleTrial=$true
    # Approved release gameplay core; balanced defensive strategy and longevity remain experimental, no QB-curve or full-sim trace.
    $SimPositionBalanceTrial=$true
    $KickoffPersonnelTrial=$true
    $FullbackUiTrial=$true
    $FullbackSimTrial=$true
    $FullbackDraftTrial=$true
    $MarketPriorityTrial=$true
    $MarketDeadlineTrial=$true
    $ReplacementProgressionTrial=$true
}
$root=Split-Path -Parent $PSScriptRoot
if($ReleaseOutputName){
    if(!$Release -or $ReleaseOutputName -cnotmatch '^[A-Za-z0-9][A-Za-z0-9 -]{0,80}$'){throw 'ReleaseOutputName requires -Release and a plain folder name.'}
    $cleanReleaseOutput=Join-Path (Join-Path $PSScriptRoot 'Build Output') $ReleaseOutputName
    if(Test-Path -LiteralPath $cleanReleaseOutput){throw 'Clean release output already exists; select a fresh name.'}
}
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
    $franchiseSources+=' /DMADDEN_IR_CAP_GUARD "'+$finance+'\InjuryCapGuard.cpp"'
    $financeTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc /I"'+$detours+'\include" "'+$financeTestsRoot+'\InjuryCapGuardTests.cpp" /Fe:InjuryCapGuardTests.exe && InjuryCapGuardTests.exe || exit /b 1'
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
    $editTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$edit+'\Tests\JerseyNumbersTests.cpp" /Fe:JerseyNumbersTests.exe && JerseyNumbersTests.exe || exit /b 1'
    $editTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$edit+'\Tests\JerseyNativeTests.cpp" /Fe:JerseyNativeTests.exe && JerseyNativeTests.exe || exit /b 1'
    $portrait=Join-Path $root 'Rosters\Portraits'
    $editTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$portrait+'\Tests\PortraitBoundTests.cpp" /Fe:PortraitBoundTests.exe && PortraitBoundTests.exe || exit /b 1'
    if($Release){
        $portraitArchive=Join-Path $portrait 'Build Output\Face Framing Final Candidate\UIS_LIB_PLAYER_PORT.dat'
        if($env:MADDEN_PORTRAIT_ARCHIVE){$portraitArchive=$env:MADDEN_PORTRAIT_ARCHIVE}
        if(!(Test-Path -LiteralPath $portraitArchive -PathType Leaf)){throw 'Verified build-input portrait archive missing; set MADDEN_PORTRAIT_ARCHIVE to the reviewed archive (not the live game).'}
        $editTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$portrait+'\Tests\PortraitMaskTests.cpp" advapi32.lib /Fe:PortraitMaskTests.exe && PortraitMaskTests.exe "'+$portraitArchive+'" || exit /b 1'
    }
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
$uiTests=''
if($Release){
    $uiFont=Join-Path $root 'Artwork\Font'
    $uiGenerated=Join-Path $uiFont 'Build Output\Release Inputs'
    $uiPython=if($env:MADDEN_PYTHON){$env:MADDEN_PYTHON}else{'python'}
    & $uiPython -B (Join-Path $uiFont 'Tools\Build-UIFonts.py') --baseline (Join-Path $root 'Borderless Window\Game\data0\UIS_LIB_FONTS.dat') --delta (Join-Path $root 'Controller Config\Build Inputs\Legacy Catalog\button-font.bdelta') --sources (Join-Path $uiFont 'Sofia Sans Sources') --out $uiGenerated
    if($LASTEXITCODE -ne 0){throw 'Exact licensed Sofia UI font bank generation failed.'}
    $uiHeader=Join-Path $root 'Artwork\UI\Header Icons'
    & $uiPython -B (Join-Path $uiHeader 'Tools\Build-HeaderMatte.py') (Join-Path $uiHeader 'Runtime Inputs\Scoped-Matte-Circle.png') (Join-Path $uiGenerated 'HeaderMatteData.generated.h')
    if($LASTEXITCODE -ne 0){throw 'Exact matte circle artwork pack generation failed.'}
    & $uiPython -B (Join-Path $root 'Artwork\_Tools\generate_runtime_art.py') --logos-output (Join-Path $uiGenerated 'LogoSamplingData.generated.h') --player-info-output (Join-Path $uiGenerated 'PlayerInfoData.generated.h')
    if($LASTEXITCODE -ne 0){throw 'Exact logo fingerprints and player-info circle generation failed.'}

    $franchiseSources+=' /DMADDEN_MODERN_UI_RELEASE /I"'+$uiGenerated+'"'
    $uiIncludes='/I"'+$uiGenerated+'" /I"'+(Join-Path $root 'Artwork\Font\Source')+'" /I"'+(Join-Path $root 'Artwork\UI\Buttons\Source')+'" /I"'+(Join-Path $root 'Artwork\UI\Header Icons\Source')+'" /I"'+(Join-Path $root 'Artwork\Roster\Portraits\Source')+'"'+' /I"'+(Join-Path $root 'Borderless Window\Native Display')+'"'
    foreach($rel in @('Artwork\Font\Tests\UiFontTrialTests.cpp','Artwork\UI\Buttons\Tests\ButtonVectorTests.cpp','Artwork\UI\Buttons\Tests\ButtonRouteTests.cpp','Artwork\UI\Header Icons\Tests\CircleTests.cpp','Artwork\UI\Header Icons\Tests\BackdropTests.cpp','Artwork\Roster\Portraits\Tests\PortraitTests.cpp','Artwork\UI\Header Icons\Tests\MatteArtTests.cpp')){
        $uiTest=Join-Path $root $rel
        $uiExe=[IO.Path]::GetFileNameWithoutExtension($uiTest)+'.exe'
        $uiTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /I"'+$detours+'\include" '+$uiIncludes+' "'+$uiTest+'" "'+$detours+'\lib.X86\detours.lib" advapi32.lib /Fe:"'+$uiExe+'" && "'+$uiExe+'" || exit /b 1'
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
if($SimPlayerAllocationTrial){
    if(!$SimLateDownTrial){throw 'Player allocation trial requires the complete sim profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\SimPlayerAllocationTrial'
    $franchiseSources+=' /DMADDEN_SIM_PLAYER_ALLOCATION_TRIAL "'+$pace+'\Source\AllocationTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$pace+'\Tests\AllocationTests.cpp" /Fe:AllocationTests.exe && AllocationTests.exe || exit /b 1'
}
if($SimPositionBalanceTrial){
    if(!$SimPlayerAllocationTrial){throw 'Position balance requires the complete allocation profile.'}
    $franchiseSources+=' /DMADDEN_SIM_POSITION_BALANCE_TRIAL'
    $paceTests=$paceTests.Replace('/O2 /MT "'+$pace+'\Tests\AllocationTests.cpp','/O2 /MT /DMADDEN_SIM_POSITION_BALANCE_TRIAL "'+$pace+'\Tests\AllocationTests.cpp')
    $paceTests=$paceTests.Replace('/O2 /MT "'+$pace+'\Tests\EfficiencyTests.cpp','/O2 /MT /DMADDEN_SIM_POSITION_BALANCE_TRIAL "'+$pace+'\Tests\EfficiencyTests.cpp')
    $paceTests=$paceTests.Replace('/O2 /MT "'+$pace+'\Tests\PassingTests.cpp','/O2 /MT /DMADDEN_SIM_POSITION_BALANCE_TRIAL "'+$pace+'\Tests\PassingTests.cpp')
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /O2 /MT /EHsc "'+$pace+'\Tests\QBPolicyTests.cpp" /Fe:QBPolicyReleaseTests.exe && QBPolicyReleaseTests.exe || exit /b 1'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /DMADDEN_QB_OBSERVATION_TRACE "'+$pace+'\Tests\QBPolicyTests.cpp" /Fe:QBPolicyTraceTests.exe && QBPolicyTraceTests.exe || exit /b 1'
}
if($KickoffPersonnelTrial){
    if(!$Release){throw 'Kickoff personnel requires the complete test profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\KickoffPersonnelTrial'
    $playbooks=Join-Path $root 'Playbooks'
    $franchiseSources+=' /DMADDEN_KICKOFF_PERSONNEL_TRIAL "'+$playbooks+'\Source\KickoffPersonnelTrial.cpp"'
}
if($FullbackUiTrial){
    if(!$Release -or !$KickoffPersonnelTrial){throw 'Fullback UI trial requires the complete kickoff test profile.'}
    $out=Join-Path $PSScriptRoot 'Build Output\FullbackUiTrial'
    $playbooks=Join-Path $root 'Playbooks'
    $franchiseSources+=' /DMADDEN_FULLBACK_UI_TRIAL "'+$playbooks+'\Source\FullbackUiTrial.cpp"'
    $paceTests+=[Environment]::NewLine+'python -B "'+$playbooks+'\Tests\fantasy_ui_fixture.py" FantasyDraft.bin RosterBreakdown.bin || exit /b 1'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$playbooks+'\Tests\FullbackUiTests.cpp" /Fe:FullbackUiTests.exe && FullbackUiTests.exe FantasyDraft.bin RosterBreakdown.bin || exit /b 1'
}
if($FullbackSimTrial){
    if(!$FullbackUiTrial -or !$SimPlayerAllocationTrial){throw 'Fullback sim trial requires the complete Fullback UI test profile.'}
    $franchiseSources+=' /DMADDEN_NO_FULLBACK_SIM_TRIAL'
    $out=Join-Path $PSScriptRoot 'Build Output\FullbackSimTrial'
}
if($FullbackDraftTrial){
    if(!$FullbackSimTrial){throw 'Fullback draft requires the complete FB test profile.'}
    $fullback=Join-Path $root 'Fullback Removal'
    $franchiseSources+=' /DMADDEN_NO_FULLBACK_DRAFT_TRIAL "'+$fullback+'\Source\NoFullbackDraft.cpp" "'+$fullback+'\Source\NoFullbackProBowl.cpp"'
    $franchiseSources+=' /DMADDEN_PROGRESSION_WEEK_RECOVERY "'+$root+'\Franchise\Player Progression\Source\WeekStateRecovery.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$fullback+'\Tests\NoFullbackDraftTests.cpp" /Fe:NoFullbackDraftTests.exe && NoFullbackDraftTests.exe || exit /b 1'
    $out=Join-Path $PSScriptRoot 'Build Output\FullbackDraftTrial'
}
if($SpecialistRosterTrial){
    if(!$Release -or !$DepthChartRelease){throw 'Specialist roster requires the combined runtime profile.'}
    $franchiseSources+=' /DMADDEN_SPECIALIST_ROSTER_TRIAL'
    $out=Join-Path $PSScriptRoot $(if($FullbackDraftTrial){'Build Output\SpecialistRosterTrial'}else{'Build Output\SpecialistRosterRelease'})
}
if($RookieScaleTrial){
    if(!$Release -or !$SpecialistRosterTrial){throw 'Rookie scale requires the complete shared runtime profile.'}
    $out=Join-Path $PSScriptRoot $(if($FullbackDraftTrial){'Build Output\RookieScaleTrial'}else{'Build Output\RookieScaleRelease'})
    $franchiseSources+=' /DMADDEN_ROOKIE_SCALE_TRIAL "'+$finance+'\RookieScaleTrial.cpp"'
    $financeTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$financeTestsRoot+'\RookieScaleTests.cpp" /Fe:RookieScaleTests.exe && RookieScaleTests.exe || exit /b 1'
    foreach($test in @('ManualExtensionTests','SceneFixtureTests','ExtensionDimTests','OffseasonReSignTests')){
        $financeTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$financeTestsRoot+'\'+$test+'.cpp" /Fe:'+$test+'.exe && '+$test+'.exe || exit /b 1'
    }
}
if($MarketPriorityTrial){
    if(!$Release -or !$SpecialistRosterTrial){throw 'Market priority trial requires the full roster runtime.'}
    $out=Join-Path $PSScriptRoot 'Build Output\MarketPriorityTrial'
    $franchiseSources+=' /DMADDEN_MARKET_PRIORITY_TRIAL'
    if($MarketDeadlineTrial){
        $out=Join-Path $PSScriptRoot 'Build Output\MarketDeadlineTrial'
        $franchiseSources+=' /DMADDEN_MARKET_DEADLINE_TRIAL'
        $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$root+'\Franchise\Depth Chart\Tests\MarketDeadlineTests.cpp" /Fe:MarketDeadlineTests.exe && MarketDeadlineTests.exe || exit /b 1'
    }
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT "'+$root+'\Franchise\Depth Chart\Tests\MarketPriorityTests.cpp" /Fe:MarketPriorityTests.exe && MarketPriorityTests.exe || exit /b 1'
}
$registryTestFlags=''
if($ReplacementProgressionTrial){
    $registryTestFlags='/DMADDEN_PROGRESSION_WEEK_RECOVERY /DMADDEN_REPLACEMENT_PROGRESSION_TRIAL'
    if(!$Release -or !$FullbackDraftTrial -or !$MarketDeadlineTrial){throw 'Replacement progression requires the full current test profile.'}
    $progression=Join-Path $root 'Franchise\Player Progression'
    $out=Join-Path $progression 'Build Output\ReplacementProgressionTrial'
    if($ReleaseOutputName){$out=$cleanReleaseOutput}
    $franchiseSources+=' /DMADDEN_REPLACEMENT_PROGRESSION_TRIAL "'+$progression+'\Source\ReplacementProgression.cpp"'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$progression+'\Tests\ReplacementModelTests.cpp" /Fe:ReplacementModelTests.exe && ReplacementModelTests.exe || exit /b 1'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$progression+'\Tests\CampDisplayTests.cpp" /Fe:CampDisplayTests.exe && CampDisplayTests.exe || exit /b 1'
    $mergedSource=Join-Path $out 'MergedLedgerTests.cpp'
    $mergedFixture=Join-Path $out ('ledger-fixture-'+[Guid]::NewGuid().ToString('N').Substring(0,8))
    $paceTests+=[Environment]::NewLine+'python -B "'+$progression+'\Tests\generate_ledger_tests.py" "'+$mergedSource+'" || exit /b 1'
    $paceTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /I"'+$progression+'\Source" "'+$mergedSource+'" /Fe:MergedLedgerTests.exe && MergedLedgerTests.exe "'+$mergedFixture+'" || exit /b 1'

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

$approvedTests=''
if($Release){
    $releaseDefines=([regex]::Matches($franchiseSources+' '+$historyOptions,'/D[A-Z0-9_]+') | ForEach-Object Value) -join ' '
    $releaseIncludes=([regex]::Matches($franchiseSources+' '+$historyOptions,'/I"[^"]+"') | ForEach-Object Value) -join ' '
    $simTests=Join-Path $root 'Franchise\Sim Stats\Tests'
    $approvedTests='cl /nologo /std:c++17 /O2 /MT /EHsc '+$releaseDefines+' '+$releaseIncludes+' /I"'+$detours+'\include" "'+$simTests+'\DefensiveAndCoachPolicyTests.cpp" /Fe:DefensiveAndCoachPolicyTests.exe && DefensiveAndCoachPolicyTests.exe || exit /b 1'
    $approvedTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /O2 /MT /EHsc "'+$simTests+'\CoachPhilosophyTests.cpp" /Fe:CoachPhilosophyTests.exe && CoachPhilosophyTests.exe || exit /b 1'
    $approvedTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /O2 /MT /EHsc "'+$root+'\Franchise\Edit Player\Tests\StableFeelingsTests.cpp" /Fe:StableFeelingsTests.exe && StableFeelingsTests.exe || exit /b 1'
    $approvedTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /O2 /MT /EHsc "'+$root+'\Franchise\Budgets\Tests\RookieCoachManagementSceneTests.cpp" /Fe:RookieCoachManagementSceneTests.exe && RookieCoachManagementSceneTests.exe || exit /b 1'
    $approvedTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /O2 /MT /EHsc "'+$root+'\Franchise\Depth Chart\Tests\RenewalBudgetPolicyTests.cpp" /Fe:RenewalBudgetPolicyTests.exe && RenewalBudgetPolicyTests.exe || exit /b 1'
    $approvedTests+=[Environment]::NewLine+'cl /nologo /std:c++17 /O2 /MT /EHsc "'+$simTests+'\InjuryCalibrationTests.cpp" /Fe:InjuryCalibrationTests.exe && InjuryCalibrationTests.exe || exit /b 1'
}
$runner=@"
@echo off
call "$vs\VC\Auxiliary\Build\vcvars32.bat" || exit /b 1
pushd "$out" || exit /b 1
cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /LD /I"$detours\include" "$PSScriptRoot\Runtime\Gameplay.cpp" "$PSScriptRoot\Runtime\Configuration.cpp" "$PSScriptRoot\Runtime\Diagnostics.cpp" "$PSScriptRoot\Runtime\GameVersion.cpp" "$PSScriptRoot\Runtime\ModuleRegistry.cpp" "$PSScriptRoot\Kickoff\KickoffTee.cpp" "$PSScriptRoot\Touchbacks\KickoffTouchback.cpp" "$PSScriptRoot\Overtime\Overtime.cpp" $franchiseSources $historyOptions advapi32.lib "$detours\lib.X86\detours.lib" /link /DEF:"$defFile" /OUT:"$dllName" || exit /b 1
if "$Release"=="True" (
 if not exist LinkedObjects mkdir LinkedObjects
 copy /y *.obj LinkedObjects\ >nul || exit /b 1
)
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
cl /nologo /std:c++17 /W4 /MT /EHsc $registryTestFlags "$PSScriptRoot\Runtime\RuntimeTests.cpp" "$PSScriptRoot\Runtime\Configuration.cpp" "$PSScriptRoot\Runtime\Diagnostics.cpp" "$PSScriptRoot\Runtime\GameVersion.cpp" "$PSScriptRoot\Runtime\ModuleRegistry.cpp" advapi32.lib /Fe:fixtures\RuntimeTests.exe || exit /b 1
fixtures\RuntimeTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "$root\Franchise\Depth Chart\Tests\ChartTransactionTests.cpp" /Fe:ChartTransactionTests.exe || exit /b 1
ChartTransactionTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "$root\Startup Videos\Tests\BootCallsTests.cpp" /Fe:BootCallsTests.exe || exit /b 1
BootCallsTests.exe || exit /b 1
$historyTests
$uiTests
$approvedTests
:verifyGameplay
dumpbin /exports "$dllName" > Gameplay.exports.txt || exit /b 1
"@
$runner | Set-Content -LiteralPath "$out\compile.cmd" -Encoding Ascii
& "$out\compile.cmd"
if($LASTEXITCODE -ne 0){throw "Native build failed, exit $LASTEXITCODE"}
if(!(Select-String -LiteralPath "$out\Gameplay.exports.txt" -Pattern '\bMaddenGameplayTickV1\b')){throw 'Missing versioned gameplay export'}
if($FranchiseSimTrace -or $FinanceCandidate){Get-FileHash -LiteralPath "$out\$dllName" | Format-List} else {Get-FileHash -LiteralPath "$out\Gameplay.dll","$out\d3d9.dll" | Format-List}
