/** @type {import('next').NextConfig} */
const repo = process.env.NEXT_PUBLIC_BASE_PATH || "";
module.exports = {
  output: "export",
  basePath: repo || undefined,
  assetPrefix: repo || undefined,
};
