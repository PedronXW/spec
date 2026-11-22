#!/usr/bin/env node
// specs — CLI do produto (M0). Executa subcomandos usando o engine.
import { specsMain } from './index.js';

void Promise.resolve(specsMain(process.argv.slice(2))).then((code: number) => {
  process.exitCode = code;
});