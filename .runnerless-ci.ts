import { Delivery, REVIEW_EVENTS, checks, policies, reviews, workflow } from "runnerless/v1";

// Runnerless compiles the trusted PR base revision. PR changes cannot approve
// themselves by changing this program. Neither gate allocates an Actions runner.
function checkPrGates(d: Delivery): void {
  if (!d.isOpenPullRequest()) return;
  const review = reviews.evaluate();
  checks.report("Codex review", review.state == "success", review.summary);
  // Fail closed during the host rollout: unsupported capability, missing CI,
  // pending attempts and unsuccessful runs must never grant a passing check.
  const health = policies.defaultBranchCi("wasm.yml");
  if (!health.ok) {
    checks.report("Main health", false, "Cannot verify latest main CI: Runnerless must support policies.defaultBranchCi.");
  } else {
    const result = health.require();
    checks.report("Main health", result.passed, result.summary);
  }
}

const program = workflow()
  .titlePolicy()
  .on("pr-gates", REVIEW_EVENTS.concat(["workflow_run", "push", "default_branch_ci"]), checkPrGates);

export function configure(): void { program.configure(); }
export function run(): void { program.run(); }
