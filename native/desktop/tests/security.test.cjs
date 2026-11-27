"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { profileFor, isInternal, isAllowedExternal } = require("../profile.cjs");
test("Windows client app IDs, data stores and updater feeds never overlap", () => {
  const a = profileFor("customer"), b = profileFor("staff");
  assert.notEqual(a.appId,b.appId);
  assert.notEqual(a.userData,b.userData);
  assert.notEqual(a.windowsFeed,b.windowsFeed);
  assert.notEqual(a.startUrl,b.startUrl);
});
test("reject invalid app channel", () => {
  assert.throws(() => profileFor("merchant"));
  assert.throws(() => profileFor("__proto__"));
});
test("staff renderer cannot navigate to customer or arbitrary hosts", () => {
  const staff = profileFor("staff");
  assert.equal(isInternal(staff,"https://staff.monic09.invalid/workspace/"), true);
  assert.equal(isInternal(staff,"https://market.monic09.invalid/market/"), false);
  assert.equal(isInternal(staff,"https://staff.monic09.invalid.evil.test/workspace/"), false);
  assert.equal(isInternal(staff,"http://staff.monic09.invalid/workspace/"), false);
  assert.equal(isInternal(staff,"https://user:pass@staff.monic09.invalid/"), false);
});
test("customer client only accepts official market and permitted public paths", () => {
  const app = profileFor("customer");
  assert.equal(isInternal(app,"https://market.monic09.invalid/market/cart/"), true);
  assert.equal(isInternal(app,"https://monic09.invalid/terms/"), true);
  assert.equal(isInternal(app,"https://staff.monic09.invalid/login/"), false);
  assert.equal(isInternal(app,"https://monic09.invalid/workspace/"), false);
});
test("external destinations strictly limited to trusted identity and checkout services", () => {
  assert.equal(isAllowedExternal("https://accounts.google.com/"), true);
  assert.equal(isAllowedExternal("https://checkout.paystack.com/test"), true);
  assert.equal(isAllowedExternal("https://checkout.paystack.com.evil.test/"), false);
  assert.equal(isAllowedExternal("file:///etc/passwd"), false);
  assert.equal(isAllowedExternal("javascript:alert(1)"), false);
});
