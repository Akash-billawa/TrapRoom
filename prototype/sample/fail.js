// Sample: stops with an error and shows no bad behaviour.
// TrapRoom must not call this run clean.
process.stderr.write("sample failed: the job did not finish\n");
process.exit(3);
