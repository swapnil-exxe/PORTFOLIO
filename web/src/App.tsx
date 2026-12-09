import { Component, Suspense, useRef, type ReactNode } from 'react'
import { Canvas } from '@react-three/fiber'
import { MotionConfig, motion, useScroll, useTransform, type MotionValue } from 'framer-motion'
import * as THREE from 'three'
import Scene from './scene/Scene'
import NoiseOverlay from './ui/NoiseOverlay'
import Resume from './ui/Resume'
import Works from './ui/Works'
import LoadingScreen from './ui/LoadingScreen'
import { useStore } from './store'

class SceneErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean }> {
  state = { hasError: false }
  static getDerivedStateFromError() {
    return { hasError: true }
  }
  render() {
    if (this.state.hasError) {
      return (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'linear-gradient(180deg, #6c8573 0%, #26333d 100%)',
          }}
          aria-hidden="true"
        />
      )
    }
    return this.props.children
  }
}

function Backdrop() {
  const setActive = useStore((s) => s.setActive)
  return (
    <mesh position={[0, 0, -40]} onClick={() => setActive(null)}>
      <planeGeometry args={[600, 300]} />
      <meshBasicMaterial transparent opacity={0} depthWrite={false} />
    </mesh>
  )
}

const COPY = {
  title: 'Swapnil Patil',
  subtitle: 'B.Tech Computer Science & Engineering · Minor in Entrepreneurship & Innovation',
  paragraphs: [
    'I’m a third-year undergraduate student at Sardar Patel Institute of Technology, Mumbai, pursuing a B.Tech in Computer Science and Engineering, with a minor in Entrepreneurship and Innovation. I work with Python, Java, JavaScript, SQL, and web technologies, and have experience building projects in AI, data analysis, machine learning, and backend systems. I also contribute to campus fashion, media, and event teams.',
  ],
}

function Hero({ cueOpacity }: { cueOpacity: MotionValue<number> }) {
  const aboutRef = useRef(null)
  const { scrollYProgress } = useScroll({
    target: aboutRef,
    offset: ['start 0.6', 'start start'],
  })
  const blur = useTransform(scrollYProgress, [0, 0.5], ['blur(0px)', 'blur(16px)'])
  const opacity = useTransform(scrollYProgress, [0, 0.5], [1, 0])
  const titleY = useTransform(scrollYProgress, [0, 1], [0, -96])
  const bodyY = useTransform(scrollYProgress, [0, 1], [0, -52])
  const titleSpacing = useTransform(scrollYProgress, [0, 1], ['0.01em', '0.32em'])

  return (
    <section id="about" className="hero" aria-label="About Swapnil Patil">
      <motion.div
        className="about"
        lang="en"
        ref={aboutRef}
        style={{ filter: blur, opacity }}
      >
        <div className="about-intro">
          <motion.h1 className="about-title" style={{ y: titleY, letterSpacing: titleSpacing }}>
            {COPY.title}
          </motion.h1>
          <motion.p className="about-subtitle" style={{ y: bodyY }}>
            {COPY.subtitle}
          </motion.p>
          {COPY.paragraphs.map((p, i) => (
            <motion.p key={i} className="about-body" style={{ y: bodyY }}>
              {p}
            </motion.p>
          ))}
          <motion.div className="hero-actions" style={{ y: bodyY }}>
            <a className="hero-cta" href="mailto:swapni15x@gmail.com">
              swapni15x@gmail.com
            </a>
            <a className="hero-cta is-secondary" href="tel:+917020169379">
              +91 7020169379
            </a>
          </motion.div>
        </div>
      </motion.div>
      <motion.div className="scroll-cue" style={{ opacity: cueOpacity }} aria-hidden="true">
        <span className="scroll-cue-label">SCROLL</span>
        <span className="scroll-cue-track">
          <span className="scroll-cue-dot" />
        </span>
      </motion.div>
    </section>
  )
}

export default function App() {
  const { scrollY } = useScroll()
  const worksRef = useRef<HTMLElement>(null)
  const { scrollYProgress: worksProgress } = useScroll({
    target: worksRef,
    offset: ['start end', 'start center'],
  })
  const fogBg = useTransform(
    worksProgress,
    [0, 1],
    ['rgba(8, 11, 18, 0)', 'rgba(8, 11, 18, 0.55)']
  )
  const scrimOpacity = useTransform(scrollY, [0, 520], [0, 0.52])
  const cueOpacity = useTransform(scrollY, [0, 160], [1, 0])
  const vh = typeof window !== 'undefined' ? window.innerHeight : 800
  const railOpacity = useTransform(scrollY, [vh * 0.5, vh * 1.1], [0, 1])
  const heroChromeOpacity = useTransform(scrollY, [0, 280], [1, 0])

  return (
    <MotionConfig reducedMotion="user">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <LoadingScreen />

      <div className="scene-bg" aria-hidden="true">
        <SceneErrorBoundary>
          <Canvas
          shadows={{ type: THREE.PCFShadowMap }}
          dpr={[1, 1.5]}
          camera={{ position: [0, 0.74, 3.25], fov: 36, near: 0.1, far: 500 }}
          gl={{ antialias: false, stencil: false, depth: true, toneMapping: THREE.ACESFilmicToneMapping }}
        >
          <color attach="background" args={['#0a0e16']} />
          <Suspense fallback={null}>
            <Backdrop />
            <Scene />
          </Suspense>
          </Canvas>
        </SceneErrorBoundary>
      </div>

      <motion.div className="scrim" style={{ opacity: scrimOpacity }} aria-hidden="true" />
      <motion.div className="stage-fog" style={{ background: fogBg }} aria-hidden="true" />
      <motion.div className="glass-rail" style={{ opacity: railOpacity }} aria-hidden="true" />

      <header className="site-header">
        <nav className="site-nav" aria-label="Primary">
          <a href="#about">About</a>
          <a href="#education">Education</a>
          <a href="#skills">Skills</a>
          <a href="#projects">Projects</a>
          <a href="#contact">Contact</a>
        </nav>
      </header>

      <motion.div className="hero-chrome" style={{ opacity: heroChromeOpacity }} aria-hidden="true">
        <div className="hero-frame" />
        <span className="hero-mark tl">+</span>
        <span className="hero-mark tr">+</span>
        <span className="hero-mark bl">+</span>
        <span className="hero-mark br">+</span>
        <div className="hero-meta hm-tl">
          <span className="hm-name">Swapnil Patil</span>
          <span>B.Tech CSE · SPIT Mumbai</span>
        </div>
        <div className="hero-meta hm-bl">Mumbai, Maharashtra</div>
      </motion.div>

      <NoiseOverlay />

      <main id="main-content" className="content">
        <Hero cueOpacity={cueOpacity} />
        <Resume lang="en" />
        <Works lang="en" innerRef={worksRef} />
        <footer className="site-footer">
          <div className="site-footer-inner">
            <div>
              <strong>Swapnil Patil</strong> · Mumbai, Maharashtra
            </div>
            <div className="site-footer-links">
              <a href="mailto:swapni15x@gmail.com">swapni15x@gmail.com</a>
              <span aria-hidden="true">·</span>
              <a href="tel:+917020169379">+91 7020169379</a>
              <span aria-hidden="true">·</span>
              <span className="footer-placeholder">LinkedIn: [Placeholder]</span>
              <span aria-hidden="true">·</span>
              <span className="footer-placeholder">GitHub: [Placeholder]</span>
              <span aria-hidden="true">·</span>
              <span>
                Original 3D portfolio code by{' '}
                <a href="https://about.senbuzy.com" target="_blank" rel="noopener noreferrer">
                  Sen Zheng
                </a>
              </span>
            </div>
          </div>
        </footer>
      </main>
    </MotionConfig>
  )
}
