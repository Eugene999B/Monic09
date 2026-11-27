"use strict";
const profiles = Object.freeze({
  customer: Object.freeze({
    appId: "com.monic09.market",
    appName: "MO9 Market",
    hostname: "market.monic09.invalid",
    startUrl: "https://market.monic09.invalid/market/",
  }),
  staff: Object.freeze({
    appId: "com.monic09.staff",
    appName: "MO9 Staff",
    hostname: "staff.monic09.invalid",
    startUrl: "https://staff.monic09.invalid/workspace/",
  }),
});
function profileFor(channel) {
  if (!Object.prototype.hasOwnProperty.call(profiles, channel)) {
    throw new Error("Unknown native application channel");
  }
  return profiles[channel];
}
module.exports = { profiles, profileFor };
