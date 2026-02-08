import React, { useState, useEffect, Suspense, useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Center, Stars, useGLTF } from '@react-three/drei';
import { MoveLeft, MoveRight, Minus, BrainCircuit, Activity, Cpu, Wifi, WifiOff } from 'lucide-react';
import { LineChart, Line, YAxis, ResponsiveContainer } from 'recharts';
import * as THREE from 'three';

// --- 0. 全局位置配置 ---
const SYSTEM_CONFIG = {
  scale: 0.02,
  position: [4, 0, 0],
  rotation: [-1.57, 0, 1.57]
};

// --- 1. 数据钩子（修复版 - 稳定的WebSocket连接）---
function useBCIData() {
  const [data, setData] = useState({
    prediction: "IDLE",
    left_power: 0,
    right_power: 0,
    alpha: 0,
    beta: 0,
    connected: false
  });
  const [history, setHistory] = useState([]);

  // 使用 useRef 防止 HMR 导致的重连
  const socketRef = useRef(null);
  const demoIntervalRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;

    const updateData = (msg, isConnected) => {
      if (!mountedRef.current) return;

      setData({
        prediction: msg.prediction,
        left_power: msg.left_power,
        right_power: msg.right_power,
        alpha: msg.alpha,
        beta: msg.beta,
        connected: isConnected
      });

      setHistory(prev => {
        const newPoint = {
          time: Date.now(),
          alpha: msg.alpha,
          beta: msg.beta,
          left: msg.left_power,
          right: msg.right_power
        };
        const newHist = [...prev, newPoint];
        if (newHist.length > 50) newHist.shift();
        return newHist;
      });
    };

    const startDemoMode = () => {
      if (demoIntervalRef.current) {
        clearInterval(demoIntervalRef.current);
      }

      let time = 0;
      demoIntervalRef.current = setInterval(() => {
        if (!mountedRef.current) return;

        time += 0.1;
        const cycle = Math.floor(time / 3) % 3;
        let pred = "IDLE";
        let l_p = 10; let r_p = 10;

        if (cycle === 1) { pred = "RIGHT_HAND"; l_p = 50; r_p = 10; }
        if (cycle === 2) { pred = "LEFT_HAND"; l_p = 10; r_p = 50; }

        updateData({
          prediction: pred,
          left_power: l_p + Math.random() * 5,
          right_power: r_p + Math.random() * 5,
          alpha: 20 + Math.sin(time) * 5,
          beta: 25 + Math.cos(time) * 5
        }, false);
      }, 50);
    };

    const connect = () => {
      if (!mountedRef.current) return;

      try {
        // 清理旧连接
        if (socketRef.current && socketRef.current.readyState !== WebSocket.CLOSED) {
          socketRef.current.onclose = null;
          socketRef.current.onerror = null;
          socketRef.current.onmessage = null;
          socketRef.current.close();
        }

        console.log('🔌 Connecting to WebSocket...');
        const ws = new WebSocket('ws://localhost:8000/ws/eeg');
        socketRef.current = ws;

        ws.onopen = () => {
          if (!mountedRef.current || ws !== socketRef.current) {
            ws.close();
            return;
          }

          console.log('✅ WebSocket connected');
          reconnectAttemptsRef.current = 0;

          // 停止Demo模式
          if (demoIntervalRef.current) {
            clearInterval(demoIntervalRef.current);
            demoIntervalRef.current = null;
          }
        };

        ws.onmessage = (event) => {
          if (!mountedRef.current || ws !== socketRef.current) return;

          try {
            const msg = JSON.parse(event.data);
            updateData(msg, true);
          } catch (e) {
            console.error('❌ Parse error:', e);
          }
        };

        ws.onerror = (error) => {
          console.error('❌ WebSocket error:', error);
        };

        ws.onclose = (event) => {
          if (!mountedRef.current || ws !== socketRef.current) return;

          console.log('🔌 WebSocket closed');

          // 启动Demo模式
          startDemoMode();

          // 指数退避重连
          reconnectAttemptsRef.current++;
          const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 10000);
          console.log(`🔄 Reconnecting in ${delay}ms...`);

          if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current);
          }

          reconnectTimeoutRef.current = setTimeout(connect, delay);
        };

      } catch (error) {
        console.error('❌ Failed to create WebSocket:', error);
        startDemoMode();
        reconnectTimeoutRef.current = setTimeout(connect, 3000);
      }
    };

    // 初始启动
    console.log('🚀 Initializing BCI data connection...');
    startDemoMode();

    // 延迟连接避免 HMR 冲突
    const initTimeout = setTimeout(connect, 500);

    // 清理函数
    return () => {
      console.log('🧹 Cleaning up BCI connection...');
      mountedRef.current = false;

      clearTimeout(initTimeout);

      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }

      if (socketRef.current) {
        socketRef.current.onclose = null;
        socketRef.current.onerror = null;
        socketRef.current.onmessage = null;
        if (socketRef.current.readyState === WebSocket.OPEN ||
          socketRef.current.readyState === WebSocket.CONNECTING) {
          socketRef.current.close();
        }
        socketRef.current = null;
      }

      if (demoIntervalRef.current) {
        clearInterval(demoIntervalRef.current);
        demoIntervalRef.current = null;
      }
    };
  }, []); // 空依赖数组 - 只在组件挂载时运行一次

  return { data, history };
}

// --- 2. 扫描环 ---
function TechRings({ color }) {
  const groupRef = useRef();
  useFrame(() => { if (groupRef.current) groupRef.current.rotation.z -= 0.005; });
  return (
    <group ref={groupRef}>
      <mesh rotation={[1.5, 0, 0]}>
        <torusGeometry args={[3.2, 0.02, 8, 100]} />
        <meshBasicMaterial color={color} wireframe />
      </mesh>
      <mesh rotation={[0, 0, 1.5]}>
        <torusGeometry args={[3.5, 0.02, 8, 100]} />
        <meshBasicMaterial color={color} wireframe />
      </mesh>
    </group>
  );
}

// --- 3. 核心：物理分区发光大脑 (修复隐形Bug版) ---
function SplitGlowBrain({ prediction }) {
  const { scene } = useGLTF('/Brain.glb');
  const solidScene = useMemo(() => scene.clone(), [scene]);
  const wireframeMeshes = useRef([]);
  const leftBrainLight = useRef();
  const rightBrainLight = useRef();

  useEffect(() => {
    wireframeMeshes.current = [];
    scene.traverse((child) => {
      if (child.isMesh) {
        // 【关键修复】
        // 1. 使用 Standard 材质
        // 2. 增加 emissive (自发光)，保证在没光的时候也能看见线框
        child.material = new THREE.MeshStandardMaterial({
          color: "#ffffff",
          emissive: "#222222", // 微弱的白光，防止全黑
          roughness: 0.4,
          metalness: 0.8,
          transparent: true,
          opacity: 0.15,
          wireframe: true,
        });
        wireframeMeshes.current.push(child);
      }
    });
    solidScene.traverse((child) => {
      if (child.isMesh) {
        child.material = new THREE.MeshBasicMaterial({ color: "#000000" });
      }
    });
  }, [scene, solidScene]);

  useFrame(() => {
    const isRightHandIntent = prediction === "RIGHT_HAND";
    const isLeftHandIntent = prediction === "LEFT_HAND";

    // 灯光强度控制 (目标强度设为 50)
    if (leftBrainLight.current) {
      const targetL = isRightHandIntent ? 50 : 0;
      leftBrainLight.current.intensity = THREE.MathUtils.lerp(leftBrainLight.current.intensity, targetL, 0.1);
    }
    if (rightBrainLight.current) {
      const targetR = isLeftHandIntent ? 50 : 0;
      rightBrainLight.current.intensity = THREE.MathUtils.lerp(rightBrainLight.current.intensity, targetR, 0.1);
    }

    // 线框颜色响应
    wireframeMeshes.current.forEach(mesh => {
      const targetOp = (isRightHandIntent || isLeftHandIntent) ? 0.4 : 0.15;
      mesh.material.opacity = THREE.MathUtils.lerp(mesh.material.opacity, targetOp, 0.1);

      if (isRightHandIntent) mesh.material.emissive.lerp(new THREE.Color("#ffaa00"), 0.1);
      else if (isLeftHandIntent) mesh.material.emissive.lerp(new THREE.Color("#00ffaa"), 0.1);
      else mesh.material.emissive.lerp(new THREE.Color("#222222"), 0.1);
    });
  });

  const LIGHT_Y = 2.5;
  const LIGHT_X = 2.0;

  return (
    <Center>
      <primitive object={solidScene} />
      <primitive object={scene} />

      {/* 左脑灯 (橙色 -> 右手) */}
      <pointLight
        ref={leftBrainLight}
        position={[-LIGHT_X, LIGHT_Y, 0]}
        color="#ffaa00"
        distance={8}
        decay={2}
      />
      {/* 橙色发光核 */}
      <mesh position={[-1.5, LIGHT_Y, 0]} scale={0.6}>
        <sphereGeometry />
        <meshBasicMaterial color="#ffaa00" transparent opacity={prediction === "RIGHT_HAND" ? 0.8 : 0} />
      </mesh>

      {/* 右脑灯 (青色 -> 左手) */}
      <pointLight
        ref={rightBrainLight}
        position={[LIGHT_X, LIGHT_Y, 0]}
        color="#00ffaa"
        distance={8}
        decay={2}
      />
      {/* 青色发光核 */}
      <mesh position={[1.5, LIGHT_Y, 0]} scale={0.6}>
        <sphereGeometry />
        <meshBasicMaterial color="#00ffaa" transparent opacity={prediction === "LEFT_HAND" ? 0.8 : 0} />
      </mesh>
    </Center>
  );
}

// --- 4. UI 面板 ---
function IntentionPanel({ prediction }) {
  const isLeft = prediction === "LEFT_HAND";
  const isRight = prediction === "RIGHT_HAND";
  const isIdle = prediction === "IDLE";

  return (
    <div style={{ position: 'absolute', bottom: 50, left: '50%', transform: 'translateX(-50%)', display: 'flex', gap: '60px', alignItems: 'center', zIndex: 10 }}>
      <div style={{ opacity: isLeft ? 1 : 0.2, transform: isLeft ? 'scale(1.2)' : 'scale(1)', transition: 'all 0.2s', textAlign: 'center', textShadow: isLeft ? '0 0 20px #00ffaa' : 'none' }}>
        <MoveLeft size={60} color="#00ffaa" />
        <div style={{ color: '#00ffaa', fontWeight: 'bold', marginTop: '10px', fontFamily: 'Courier New' }}>LEFT HAND</div>
        <div style={{ fontSize: '0.6rem', color: '#666' }}>RIGHT CORTEX</div>
      </div>
      <div style={{ opacity: isIdle ? 1 : 0.2, textAlign: 'center' }}>
        <Minus size={40} color="#666" />
        <div style={{ color: '#666', fontFamily: 'Courier New' }}>IDLE</div>
      </div>
      <div style={{ opacity: isRight ? 1 : 0.2, transform: isRight ? 'scale(1.2)' : 'scale(1)', transition: 'all 0.2s', textAlign: 'center', textShadow: isRight ? '0 0 20px #ffaa00' : 'none' }}>
        <MoveRight size={60} color="#ffaa00" />
        <div style={{ color: '#ffaa00', fontWeight: 'bold', marginTop: '10px', fontFamily: 'Courier New' }}>RIGHT HAND</div>
        <div style={{ fontSize: '0.6rem', color: '#666' }}>LEFT CORTEX</div>
      </div>
    </div>
  );
}

// --- 5. 主程序 ---
export default function App() {
  const { data, history } = useBCIData();
  const { prediction, left_power, right_power, connected } = data;

  let mainColor = "#00ccff";
  if (prediction === "RIGHT_HAND") mainColor = "#ffaa00";
  if (prediction === "LEFT_HAND") mainColor = "#00ffaa";

  return (
    <div style={{ width: '100vw', height: '100vh', background: '#000000', color: 'white', fontFamily: 'Courier New, monospace', overflow: 'hidden' }}>

      <div style={{ position: 'absolute', top: 30, left: 30, zIndex: 10, borderLeft: `2px solid ${mainColor}`, paddingLeft: '15px', transition: 'border 0.3s' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <BrainCircuit color={mainColor} size={24} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', letterSpacing: '2px' }}>NEURO<span style={{ color: mainColor }}>LINK</span></h1>
        </div>
        <div style={{ fontSize: '0.7rem', color: '#888', marginTop: '5px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Cpu size={12} /> MODEL: CSP-LDA //
          {connected ? <Wifi size={12} color="#00ff00" /> : <WifiOff size={12} color="orange" />}
          {connected ? "ONLINE" : "SIMULATION"}
        </div>
      </div>

      <IntentionPanel prediction={prediction} />

      <div style={{ position: 'absolute', top: 30, right: 30, zIndex: 10, width: '300px' }}>
        <div style={{ background: 'rgba(0,0,0,0.8)', padding: '20px', border: '1px solid #333' }}>
          <div style={{ color: '#888', fontSize: '0.7rem', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '5px' }}>
            <Activity size={12} /> FEATURE EXTRACTION
          </div>
          <div style={{ marginBottom: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#ffaa00', fontSize: '0.7rem' }}>LEFT HEMI (R-HAND)</span>
            <span style={{ color: '#fff', fontSize: '0.8rem' }}>{left_power.toFixed(1)}</span>
          </div>
          <div style={{ height: '4px', background: '#331100', width: '100%', marginBottom: '20px' }}>
            <div style={{ width: `${Math.min(left_power * 1.5, 100)}%`, height: '100%', background: '#ffaa00', transition: 'width 0.1s' }} />
          </div>
          <div style={{ marginBottom: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#00ffaa', fontSize: '0.7rem' }}>RIGHT HEMI (L-HAND)</span>
            <span style={{ color: '#fff', fontSize: '0.8rem' }}>{right_power.toFixed(1)}</span>
          </div>
          <div style={{ height: '4px', background: '#002211', width: '100%', marginBottom: '20px' }}>
            <div style={{ width: `${Math.min(right_power * 1.5, 100)}%`, height: '100%', background: '#00ffaa', transition: 'width 0.1s' }} />
          </div>
          <div style={{ height: '80px', width: '100%', marginLeft: '-20px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={history}>
                <YAxis domain={['auto', 'auto']} hide />
                <Line type="monotone" dataKey="alpha" stroke="#00ccff" strokeWidth={1} dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="beta" stroke="#ffaa00" strokeWidth={1} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <Canvas dpr={[1, 2]} camera={{ position: [0, 0, 10], fov: 45 }} gl={{ antialias: false }}>
        <color attach="background" args={['#000000']} />

        {/* 【关键修复】添加环境光，保证在灯光为0时大脑也可见 */}
        <ambientLight intensity={1.5} />

        <Suspense fallback={null}>
          <group
            position={SYSTEM_CONFIG.position}
            rotation={SYSTEM_CONFIG.rotation}
            scale={[SYSTEM_CONFIG.scale, SYSTEM_CONFIG.scale, SYSTEM_CONFIG.scale]}
          >
            <SplitGlowBrain prediction={prediction} />
            <TechRings color={mainColor} />
          </group>
        </Suspense>

        <Stars radius={150} depth={50} count={1000} factor={4} fade />
        <OrbitControls
          makeDefault
          enableZoom={true}
          enablePan={false}
          target={SYSTEM_CONFIG.position}
          minAzimuthAngle={-1.0}
          maxAzimuthAngle={1.0}
        />
      </Canvas>
    </div>
  );
}