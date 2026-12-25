/** Export estático: FastAPI sirve estos archivos y la API en el mismo servicio de Cloud Run. */
const nextConfig = {
  output: "export",
  images: { unoptimized: true },
  reactStrictMode: true,
};
export default nextConfig;
