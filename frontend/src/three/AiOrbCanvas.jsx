import React, { useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Float, Line } from "@react-three/drei";

function OrbCore({ activeAgent }) {
  const meshRef = useRef();
  const ringRef = useRef();

  useFrame((_, delta) => {
    const speed = activeAgent ? 1.4 : 0.35;
    if (meshRef.current) meshRef.current.rotation.y += delta * speed;
    if (ringRef.current) {
      ringRef.current.rotation.x += delta * 0.4;
      ringRef.current.rotation.z += delta * 0.25;
    }
  });

  const nodes = useMemo(() => ([
    { id: "calling", label: "Calling", pos: [-2.4, 1.1, 0], color: "#20D9E8" },
    { id: "detail", label: "Detail", pos: [2.4, 1.1, 0], color: "#9270FF" },
    { id: "decision", label: "Decision", pos: [0, -2.1, 0], color: "#B5F36B" },
  ]), []);

  return (
    <group>
      <Float speed={1.5} floatIntensity={0.4}>
        <mesh ref={meshRef}>
          <icosahedronGeometry args={[1.05, 3]} />
          <meshStandardMaterial
            color="#20D9E8"
            emissive="#9270FF"
            emissiveIntensity={activeAgent ? 1.2 : 0.55}
            wireframe={false}
            roughness={0.2}
            metalness={0.8}
          />
        </mesh>
      </Float>

      <mesh ref={ringRef}>
        <torusGeometry args={[1.55, 0.03, 16, 100]} />
        <meshBasicMaterial color="#20D9E8" transparent opacity={0.65} />
      </mesh>

      {nodes.map((n) => {
        const isLit = activeAgent === n.id;
        return (
          <group key={n.id}>
            <mesh position={n.pos}>
              <sphereGeometry args={[isLit ? 0.34 : 0.24, 24, 24]} />
              <meshStandardMaterial color={n.color} emissive={n.color} emissiveIntensity={isLit ? 1.6 : 0.6} />
            </mesh>
            <Line points={[[0, 0, 0], n.pos]} color={n.color} lineWidth={isLit ? 3 : 1.2} transparent opacity={isLit ? 0.95 : 0.45} />
          </group>
        );
      })}
    </group>
  );
}

export default function AiOrbCanvas({ activeAgent = null }) {
  const [webglFailed, setWebglFailed] = useState(false);

  if (webglFailed) {
    return (
      <div className="h-64 rounded-2xl border border-[#20D9E8]/30 bg-[#181F35] flex items-center justify-center relative overflow-hidden">
        <div className="w-28 h-28 rounded-full bg-gradient-to-tr from-[#20D9E8] to-[#9270FF] blur-sm animate-pulse" />
        <span className="absolute bottom-3 text-xs text-[#9AA7C2]">CSS Fallback Mode (WebGL unavailable)</span>
      </div>
    );
  }

  return (
    <div className="h-72 w-full rounded-2xl overflow-hidden border border-[#20D9E8]/25 bg-[#101426]/80">
      <Canvas camera={{ position: [0, 0, 5.4], fov: 45 }} onCreated={({ gl }) => {
        if (!gl) setWebglFailed(true);
      }}>
        <ambientLight intensity={0.7} />
        <pointLight position={[4, 4, 4]} intensity={2} color="#20D9E8" />
        <pointLight position={[-4, -3, 2]} intensity={1.8} color="#9270FF" />
        <OrbCore activeAgent={activeAgent} />
        <OrbitControls enableZoom={false} enablePan={false} />
      </Canvas>
    </div>
  );
}
