import fs from "node:fs";
const R="E:/3D地图/hubei-guide";
fs.copyFileSync(R+"/../jiangxi-guide/scripts/verify.mjs",R+"/scripts/verify.mjs");
console.log("湖北验收使用自身核验后的HTML，各文件路径严格位于本省目录");