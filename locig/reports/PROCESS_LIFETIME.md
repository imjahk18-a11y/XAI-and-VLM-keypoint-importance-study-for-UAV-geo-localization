# Detached Windows process verification

A disposable VS Code instance launched the actual run_autonomous.ps1 against the completed research checkpoints. Its extension requested a normal quit in that instance. The independent observer saw editor process 4136 exit with code 0. The research process 10564 was still alive and wrote the completed analysis checkpoint 9.58 seconds after the observer confirmed editor exit. The active user workspace was left open. This validates editor shutdown and resume/finalization on this machine. Sleep, power loss, and shutdown were outside the test.
