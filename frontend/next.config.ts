import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Salida autocontenida para la imagen de producción (specs/005-despliegue).
  output: "standalone",
};

export default nextConfig;
