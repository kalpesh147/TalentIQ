import { Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import NetworkGraph from "./NetworkGraph";

export default function HeroCanvas() {
  return (
    <div className="absolute inset-0">
      <Canvas
        camera={{ position: [0, 0, 8], fov: 45 }}
        dpr={[1, 1.5]}
        gl={{ antialias: true, alpha: true }}
      >
        <ambientLight intensity={0.3} />
        <pointLight position={[5, 5, 5]} intensity={40} color="#6366f1" />
        <pointLight position={[-5, -3, -5]} intensity={20} color="#22d3ee" />
        <Suspense fallback={null}>
          <NetworkGraph />
        </Suspense>
      </Canvas>
    </div>
  );
}