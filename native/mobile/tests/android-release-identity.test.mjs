import test from "node:test";
import assert from "node:assert/strict";
import {createRequire} from "node:module";

const {profileFor} = createRequire(import.meta.url)("../profile.cjs");

test("the public MO9 Android client keeps a stable customer-only package identity", () => {
  const customer = profileFor("customer");
  const staff = profileFor("staff");
  assert.equal(customer.appId, "com.monic09.market");
  assert.equal(customer.appName, "MO9 Market");
  assert.equal(customer.hostname, "market.monic09.invalid");
  assert.equal(customer.startUrl, "https://market.monic09.invalid/market/");
  assert.notEqual(customer.appId, staff.appId);
  assert.notEqual(customer.startUrl, staff.startUrl);
});
