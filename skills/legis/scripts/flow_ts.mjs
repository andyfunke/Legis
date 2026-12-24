// The canary runtime for a TypeScript test run, loaded with node --import. It never throws.
// Every firing is one line: order, monotonic nanoseconds, test, key.
import fs from 'node:fs';
import { beforeEach } from 'node:test';

const path = process.env.RHA_FLOW_FILE;
const limit = Number(process.env.RHA_FLOW_LIMIT || 1000000);
let seq = 0, test = '', fd = null;

if (path) {
  beforeEach((t) => { test = t.name; });
  globalThis.__rha_flow = (key) => {
    try {
      if (fd === null) fd = fs.openSync(path, 'a', 0o600);
      seq += 1;
      if (seq > limit) {
        if (seq === limit + 1) fs.writeSync(fd, 'truncated\n');
        return;
      }
      fs.writeSync(fd, `${seq}\t${process.hrtime.bigint()}\t${test}\t${key}\n`);
    } catch {}
  };
}
