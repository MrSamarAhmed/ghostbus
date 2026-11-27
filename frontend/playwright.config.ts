import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import { defineConfig, devices } from '@playwright/test';

const port=8765;
export default defineConfig({
  testDir:'./e2e',
  fullyParallel:false,
  workers:1,
  use:{
    ...devices['Desktop Chrome'],
    baseURL:`http://127.0.0.1:${port}`,
    launchOptions:process.env.GHOSTBUS_CHROME ? {executablePath:process.env.GHOSTBUS_CHROME} : {},
  },
  webServer:{
    command:`cd .. && "$GHOSTBUS_PYTHON" -m uvicorn backend.app:app --host 127.0.0.1 --port ${port}`,
    url:`http://127.0.0.1:${port}/api/health`,
    env:{GHOSTBUS_PYTHON:process.env.GHOSTBUS_PYTHON ?? '.venv/bin/python', GHOSTBUS_DB:join(mkdtempSync(join(tmpdir(),'ghostbus-e2e-')),'test.sqlite')},
  },
});
