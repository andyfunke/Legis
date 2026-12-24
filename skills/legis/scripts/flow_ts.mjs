// The canary runtime for a TypeScript test run, loaded with node --import. It never throws.
// Every firing is one line: order, monotonic nanoseconds, test, key.
//
// Tests may run at the same time, so "the current test" is not one variable. node:test runs each
// test inside an async resource of type 'Test'; everything it starts inherits that owner.
import fs from 'node:fs';
import { createHook, executionAsyncId } from 'node:async_hooks';

const path = process.env.RHA_FLOW_FILE;
const limit = Number(process.env.RHA_FLOW_LIMIT || 1000000);
let seq = 0, fd = null;

if (path) {
  const owners = new Map();
  createHook({
    init(id, type, trigger, resource) {
      const test = type === 'Test' ? resource : owners.get(executionAsyncId());
      if (test) owners.set(id, test);
    },
    destroy(id) { owners.delete(id); },
  }).enable();
  globalThis.__rha_flow = (key) => {
    try {
      if (fd === null) fd = fs.openSync(path, 'a', 0o600);
      seq += 1;
      if (seq > limit) {
        if (seq === limit + 1) fs.writeSync(fd, 'truncated\n');
        return;
      }
      const owner = owners.get(executionAsyncId());
      // Hooks and suite bodies serve no single test, so their firings carry none.
      const test = owner?.constructor.name === 'Test' ? owner.name : '';
      fs.writeSync(fd, `${seq}\t${process.hrtime.bigint()}\t${test}\t${key}\n`);
    } catch {}
  };
}
