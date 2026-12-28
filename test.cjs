const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const vm = require("node:vm");
const core = vm.createContext({});
vm.runInContext(fs.readFileSync(__dirname + "/core.js", "utf8"), core);
test("mask protects neutral highlights", () =>
  assert.equal(core.clean([220, 220, 220, 255], 1, 1, 200, [1]).out[0], 220));
test("whiten background", () =>
  assert.equal(core.clean([221, 220, 220, 255], 1, 1, 200, [0]).changed, 1));
test("retain color", () =>
  assert.equal(core.clean([245, 210, 210, 255], 1, 1, 200, [0]).changed, 0));
