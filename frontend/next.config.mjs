/** @type {import('next').NextConfig} */
const nextConfig = {
  // Strictly client-side static export per assignment requirement
  output: "export",
  trailingSlash: true,
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
