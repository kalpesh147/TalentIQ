import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

const NODE_COUNT = 40;

function randomSpherePoint(radius: number): THREE.Vector3 {
  const theta = Math.random() * Math.PI * 2;
  const phi = Math.acos(2 * Math.random() - 1);
  const r = radius * Math.cbrt(Math.random());
  return new THREE.Vector3(
    r * Math.sin(phi) * Math.cos(theta),
    r * Math.sin(phi) * Math.sin(theta),
    r * Math.cos(phi)
  );
}

export default function NetworkGraph() {
  const groupRef = useRef<THREE.Group>(null);

  const nodes = useMemo(
    () => Array.from({ length: NODE_COUNT }, () => randomSpherePoint(3.2)),
    []
  );

  const edges = useMemo(() => {
    const lines: [THREE.Vector3, THREE.Vector3][] = [];
    nodes.forEach((point, i) => {
      const distances = nodes
        .map((other, j) => ({ j, dist: point.distanceTo(other) }))
        .filter((d) => d.j !== i)
        .sort((a, b) => a.dist - b.dist)
        .slice(0, 2);
      distances.forEach(({ j }) => lines.push([point, nodes[j]]));
    });
    return lines;
  }, [nodes]);

  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.12;
      groupRef.current.rotation.x = Math.sin(Date.now() * 0.0001) * 0.15;
    }
  });

  return (
    <group ref={groupRef}>
      {nodes.map((pos, i) => (
        <mesh key={i} position={pos}>
          <sphereGeometry args={[0.045, 12, 12]} />
          <meshStandardMaterial
            color="#818cf8"
            emissive="#6366f1"
            emissiveIntensity={1.5}
            toneMapped={false}
          />
        </mesh>
      ))}
      {edges.map(([a, b], i) => (
        <Line key={i} start={a} end={b} />
      ))}
    </group>
  );
}

function Line({ start, end }: { start: THREE.Vector3; end: THREE.Vector3 }) {
  const points = useMemo(() => [start, end], [start, end]);
  const geometry = useMemo(
    () => new THREE.BufferGeometry().setFromPoints(points),
    [points]
  );
  return (
    <line geometry={geometry}>
      <lineBasicMaterial color="#4338ca" transparent opacity={0.25} />
    </line>
  );
}