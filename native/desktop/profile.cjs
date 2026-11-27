"use strict";
const profiles = Object.freeze({
  customer: Object.freeze({
    appId: "com.monic09.market.windows", productName: "MO9 Market",
    userData: "MO9-Market", startUrl: "https://market.monic09.invalid/market/",
    hosts: ["market.monic09.invalid", "monic09.invalid"],
    windowsFeed: "https://downloads.monic09.invalid/windows/customer/",
  }),
  staff: Object.freeze({
    appId: "com.monic09.staff.windows", productName: "MO9 Staff",
    userData: "MO9-Staff", startUrl: "https://staff.monic09.invalid/workspace/",
    hosts: ["staff.monic09.invalid"],
    windowsFeed: "https://downloads.monic09.invalid/windows/staff/",
  }),
});
function profileFor(channel) {
  if (!Object.prototype.hasOwnProperty.call(profiles, channel)) {
    throw Error("Invalid native application channel");
  }
  return profiles[channel];
}
function isInternal(profile, value) {
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || url.port) return false;
    if (!profile.hosts.includes(url.hostname.toLowerCase())) return false;
    if (profile === profiles.staff) return true; // staff domain, server enforces auth
    if (url.hostname === "market.monic09.invalid") return url.pathname.startsWith("/market/");
    return new Set(["/", "/apps/", "/about/", "/faq/", "/contact/",
      "/delivery/", "/returns-policy/", "/terms/", "/privacy/"]).has(url.pathname);
  } catch (_) { return false; }
}
function isAllowedExternal(value) {
  try {
    const u = new URL(value);
    if (u.protocol !== "https:" || u.username || u.password || u.port) return false;
    // OAuth/hosted payment links in the user's default secure browser.
    return ["accounts.google.com", "checkout.paystack.com",
      "paystack.com", "paystack.shop", "paylink.hubtel.com",
      "app.hubtel.com", "apps.apple.com", "play.google.com"].includes(u.hostname);
  } catch (_) { return false; }
}
module.exports = { profileFor, isInternal, isAllowedExternal };
