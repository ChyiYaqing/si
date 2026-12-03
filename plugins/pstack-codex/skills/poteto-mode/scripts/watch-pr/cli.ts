import { setTimeout as delay } from "node:timers/promises";
import { parseArgs as parseNodeArgs } from "node:util";
import {
  GhGitHubReader,
  WatcherQueryError,
  discoverStack,
  resolveContext,
} from "./github.ts";
import {
  runQueued,
  runSimple,
  statusQueryVerdict,
  verdictFactory,
  type WatchClock,
} from "./policy.ts";
import { renderJson, renderPretty } from "./render.ts";
import type * as T from "./types.ts";
import { nonEmpty, parsePrNumber } from "./types.ts";
export interface CliOptions {
  readonly owner: string | null;
  readonly repo: string | null;
  readonly pr: T.PrNumber | null;
  readonly mode: T.WatchMode;
  readonly stackPrs: readonly T.PrNumber[];
  readonly statusOnly: boolean;
  readonly pretty: boolean;
  readonly polling: T.PollingOptions;
}
function positiveNumber(value: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed <= 0)
    throw new UsageError("must be greater than zero");
  return parsed;
}
function nonNegativeNumber(value: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed < 0)
    throw new UsageError("must be zero or greater");
  return parsed;
}
function positiveInteger(value: string): number {
  const parsed = Number(value);
  if (!Number.isInteger(parsed) || parsed <= 0)
    throw new UsageError("must be a positive integer");
  return parsed;
}
function prNumber(value: string): T.PrNumber {
  try {
    return parsePrNumber(Number(value.replace(/^#/, "")));
  } catch {
    throw new UsageError("must be a positive integer");
  }
}
function stackPrList(value: string): T.NonEmpty<T.PrNumber> {
  const numbers = value.split(",").map((part) => prNumber(part.trim()));
  if (new Set(numbers).size !== numbers.length)
    throw new UsageError("contains a duplicate PR");
  const parsed = nonEmpty(numbers);
  if (parsed === null) throw new UsageError("cannot be empty");
  return parsed;
}
class UsageError extends Error {}

const options = {
  owner: { type: "string", value: "owner", description: "GitHub repository owner" },
  repo: { type: "string", value: "repo", description: "GitHub repository name" },
  pr: { type: "string", value: "number", description: "pull request number" },
  stack: { type: "boolean", description: "watch the connected open stack" },
  "queued-stack": { type: "boolean", description: "watch the captured stack until all PRs merge" },
  "stack-prs": { type: "string", value: "n,...", description: "frozen bottom-to-top queue (queued mode only)" },
  interval: { type: "string", value: "seconds", default: "60", description: "poll interval" },
  "sweep-interval": { type: "string", value: "seconds", default: "300", description: "whole-stack sweep interval" },
  timeout: { type: "string", value: "seconds", default: "0", description: "deadline; 0 disables it" },
  "max-query-errors": { type: "string", value: "count", default: "5", description: "consecutive query-error budget" },
  "status-only": { type: "boolean", description: "print one status table and exit 0" },
  "allow-draft": { type: "boolean", description: "do not treat a draft as a merge gate" },
  pretty: { type: "boolean", description: "render human text instead of JSON" },
  help: { type: "boolean", short: "h", description: "display help" },
} as const;

function optionLabel(name: keyof typeof options): string {
  const option = options[name];
  return "value" in option ? `--${name} <${option.value}>` : `--${name}`;
}

const help = [
  "Usage: watch-pr [options]",
  "",
  "Watch one pull request, a connected stack, or an immutable queued stack.",
  "JSON (NDJSON while polling) is the default; --pretty renders human text.",
  "",
  "Options:",
  ...Object.keys(options).map((key) => {
    const name = key as keyof typeof options;
    const option = options[name];
    const fallback = "default" in option ? ` (default: ${option.default})` : "";
    const label = name === "help" ? "-h, --help" : optionLabel(name);
    return `  ${label.padEnd(28)}${option.description}${fallback}`;
  }),
  "",
].join("\n");

function readValue<T>(
  name: keyof typeof options,
  value: string,
  parse: (value: string) => T
): T {
  try {
    return parse(value);
  } catch (error) {
    if (!(error instanceof UsageError)) throw error;
    throw new UsageError(`option '${optionLabel(name)}' argument '${value}' is invalid. ${error.message}`);
  }
}

export function parseArgs(
  argv: readonly string[],
  io: Pick<CliRuntime, "stdout" | "stderr">
): CliOptions | null {
  const raw = (() => {
    try {
      return parseNodeArgs({ args: [...argv], options }).values;
    } catch (error) {
      if (!(error instanceof TypeError) || !("code" in error) ||
          !String(error.code).startsWith("ERR_PARSE_ARGS_")) throw error;
      throw new UsageError(error.message);
    }
  })();
  if (raw.help) {
    io.stdout(help);
    return null;
  }
  if (raw.stack && raw["queued-stack"])
    throw new UsageError("--stack and --queued-stack cannot be used together");
  if (raw["stack-prs"] !== undefined && !raw["queued-stack"])
    throw new UsageError("--stack-prs requires --queued-stack");
  return {
    owner: raw.owner ?? null,
    repo: raw.repo ?? null,
    pr: raw.pr === undefined ? null : readValue("pr", raw.pr, prNumber),
    mode: raw["queued-stack"] ? "queued-stack" : raw.stack ? "stack" : "single",
    stackPrs: raw["stack-prs"] === undefined
      ? [] : readValue("stack-prs", raw["stack-prs"], stackPrList),
    statusOnly: raw["status-only"] ?? false,
    pretty: raw.pretty ?? false,
    polling: {
      interval: readValue("interval", raw.interval, positiveNumber),
      sweepInterval: readValue("sweep-interval", raw["sweep-interval"], positiveNumber),
      timeout: readValue("timeout", raw.timeout, nonNegativeNumber),
      maxQueryErrors: readValue("max-query-errors", raw["max-query-errors"], positiveInteger),
      allowDraft: raw["allow-draft"] ?? false,
    },
  };
}
export interface CliRuntime {
  readonly reader: T.GitHubReader;
  readonly clock: WatchClock;
  readonly stdout: (value: string) => void;
  readonly stderr: (value: string) => void;
}
function realRuntime(): CliRuntime {
  return {
    reader: new GhGitHubReader(),
    clock: {
      now: () => performance.now() / 1_000,
      observedAt: () => new Date().toISOString(),
      sleep: async (seconds) => {
        await delay(seconds * 1_000);
      },
    },
    stdout: (value) => process.stdout.write(value),
    stderr: (value) => process.stderr.write(value),
  };
}
export async function main(
  argv: readonly string[],
  runtime: CliRuntime = realRuntime()
): Promise<number> {
  let options: CliOptions | null;
  try {
    options = parseArgs(argv, runtime);
  } catch (error) {
    if (!(error instanceof UsageError)) throw error;
    runtime.stderr(`error: ${error.message}\n`);
    return 64;
  }
  if (options === null) return 0;
  const render = options.pretty ? renderPretty : renderJson;
  const emit = (verdict: T.ProgressVerdict): void =>
    runtime.stdout(render(verdict));
  let contexts: T.NonEmpty<T.PrContext>;
  try {
    const seed = await resolveContext({
      reader: runtime.reader,
      owner: options.owner,
      repo: options.repo,
      pr: options.pr ?? options.stackPrs[0] ?? null,
    });
    contexts =
      nonEmpty(options.stackPrs.map((number) => ({ ...seed, number }))) ??
      (options.mode === "single"
        ? [seed]
        : await discoverStack(runtime.reader, seed));
  } catch (error) {
    if (!(error instanceof WatcherQueryError)) throw error;
    const verdict = statusQueryVerdict(
      verdictFactory(runtime.clock, options.mode),
      1,
      error.failure
    );
    runtime.stdout(render(verdict));
    return verdict.exitCode;
  }
  const dependencies = { reader: runtime.reader, clock: runtime.clock, emit };
  const verdict =
    options.mode === "queued-stack" && !options.statusOnly
      ? await runQueued({ dependencies, contexts, options: options.polling })
      : await runSimple({
          dependencies,
          contexts,
          mode: options.mode,
          statusOnly: options.statusOnly,
          options: options.polling,
        });
  runtime.stdout(render(verdict));
  return verdict.exitCode;
}
