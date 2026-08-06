/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  reactStrictMode: true,
  transpilePackages: ["ketcher-react", "ketcher-core", "ketcher-standalone"],
};

export default nextConfig;
