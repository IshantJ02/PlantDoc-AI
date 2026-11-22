// PlantDoc AI — Experimental Awwwards-Level Digital Exhibition
// "Teaching a machine to look at a living thing."
// Prototype Specimen: Solanum lycopersicum (Tomato Leaf with Early Blight)

import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence, useScroll, useSpring, useTransform, MotionConfig } from 'motion/react';
import {
  ArrowRight, Search, Play
} from 'lucide-react';

// ============================================
// DATA MODELS & BOTANICAL METRICS
// ============================================

interface KnowledgeNode {
  id: string;
  name: string;
  type: 'SPECIMEN' | 'PATHOGEN' | 'SYMPTOM' | 'ENVIRONMENT' | 'TREATMENT';
  description: string;
  evidenceWeight: string;
  links: string[];
}

const KNOWLEDGE_GRAPH: Record<string, KnowledgeNode> = {
  specimen: {
    id: 'specimen',
    name: 'Solanum lycopersicum',
    type: 'SPECIMEN',
    description: 'Domesticated diploid heirloom tomato. Susceptible to Alternaria complex foliar diseases under prolonged high humidity.',
    evidenceWeight: '99.4% Taxon Match',
    links: ['pathogen', 'symptom', 'environment'],
  },
  pathogen: {
    id: 'pathogen',
    name: 'Alternaria solani',
    type: 'PATHOGEN',
    description: 'Dematiaceous filamentous ascomycete causing Early Blight. Overwinters on crop debris and wild solanaceous weeds.',
    evidenceWeight: '87.0% Calibrated Probability',
    links: ['specimen', 'symptom', 'treatment'],
  },
  symptom: {
    id: 'symptom',
    name: 'Concentric Target Lesions',
    type: 'SYMPTOM',
    description: 'Dark brown to black necrotic spots with concentric ring ridges resembling target boards, enclosed by chlorotic yellow halos.',
    evidenceWeight: '18.7% Foliar Surface Involved',
    links: ['pathogen', 'specimen'],
  },
  environment: {
    id: 'environment',
    name: 'Microclimate (>85% RH, 24-29°C)',
    type: 'ENVIRONMENT',
    description: 'Extended leaf wetness (>2 hours) from overhead sprinkling or persistent morning dew catalyzes conidial germination.',
    evidenceWeight: 'Epidemiological Correlate',
    links: ['specimen', 'pathogen'],
  },
  treatment: {
    id: 'treatment',
    name: 'Liquid Copper Octanoate',
    type: 'TREATMENT',
    description: 'Fixed copper formulation providing preventative multi-site fungicidal barrier against conidial attachment.',
    evidenceWeight: 'OMRI-Listed Protocol',
    links: ['pathogen'],
  },
};

const CHAPTERS = [
  { id: 'ch-photograph', label: '01 / PHOTOGRAPH', title: 'The Living Specimen' },
  { id: 'ch-cv', label: '02 / SCAN', title: 'Computer Vision' },
  { id: 'ch-segmentation', label: '03 / ISOLATE', title: 'Contour Segmentation' },
  { id: 'ch-data', label: '04 / DATA', title: 'Image to Matrix' },
  { id: 'ch-veins', label: '05 / VEINS', title: 'Vascular Network' },
  { id: 'ch-logic', label: '06 / LOGIC', title: 'Decision Integrity' },
  { id: 'ch-diagnosis', label: '07 / DIAGNOSIS', title: 'Pathology & Evidence' },
  { id: 'ch-gradcam', label: '08 / GRAD-CAM', title: 'Attention Inspection' },
  { id: 'ch-timeline', label: '09 / TIMELINE', title: 'Longitudinal Delta' },
  { id: 'ch-solutions', label: '10 / SOLUTIONS', title: 'Resource Discovery' },
  { id: 'ch-ask', label: '11 / ASK', title: 'Specimen Intelligence' },
  { id: 'ch-graph', label: '12 / GRAPH', title: 'Knowledge Network' },
  { id: 'ch-observatory', label: '13 / MACHINE', title: 'The Machine Room' },
];

export default function Landing() {
  const navigate = useNavigate();

  // Custom Cursor
  const [cursorPos, setCursorPos] = useState({ x: -100, y: -100 });
  const [cursorReticle, setCursorReticle] = useState(false);
  const [cursorRegion, setCursorRegion] = useState<string | null>(null);
  const [specimenCoords, setSpecimenCoords] = useState({ x: 0, y: 0 });

  // Navigation & Scroll
  const [activeChapter, setActiveChapter] = useState('01 / PHOTOGRAPH');
  const heroContainerRef = useRef<HTMLDivElement | null>(null);
  const { scrollYProgress: heroProgress } = useScroll({
    target: heroContainerRef,
    offset: ['start start', 'end end'],
  });

  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 120, damping: 30, restDelta: 0.001 });

  // Pinned Hero transforms: text emerges fully in front before page scrolls away
  const yLook = useTransform(heroProgress, [0, 0.35], [0, -30]);
  const yCloser = useTransform(heroProgress, [0, 0.35], [0, 40]);

  // Dynamic Depth: Text steps from behind the leaf to the front as user scrolls through pinned hero
  const textBehindOpacity = useTransform(heroProgress, [0, 0.3], [1, 0]);
  const textBehindScale = useTransform(heroProgress, [0, 0.3], [1, 0.94]);
  const textFrontOpacity = useTransform(heroProgress, [0, 0.05, 0.3], [0, 0.6, 1]);
  const textFrontScale = useTransform(heroProgress, [0, 0.3], [0.94, 1.03]);
  const textFrontY = useTransform(heroProgress, [0, 0.3], [15, 0]);
  const cueOpacity = useTransform(heroProgress, [0, 0.3, 0.7], [1, 0.8, 0]);

  // Interactive Section States
  const [decisionCase, setDecisionCase] = useState<'confident' | 'uncertain' | 'nonplant'>('confident');
  const [gradCamSplit, setGradCamSplit] = useState(52); // Percentage 0-100
  const [evidenceMode, setEvidenceMode] = useState<'answer' | 'why'>('why');
  const [timelineIndex, setTimelineIndex] = useState(2); // 0=Day 1, 1=Day 8, 2=Day 17, 3=Day 31
  const [comparatorSplit, setComparatorSplit] = useState(50);
  const [selectedSolutionPillar, setSelectedSolutionPillar] = useState<'manage' | 'understand' | 'identify' | 'prevent' | 'care'>('manage');
  const [selectedQuestion, setSelectedQuestion] = useState(0);
  const [activeGraphNode, setActiveGraphNode] = useState<string>('pathogen');
  const [isTransitioningToApp, setIsTransitioningToApp] = useState(false);

  // Canvas Particle System Ref
  const particleCanvasRef = useRef<HTMLCanvasElement | null>(null);

  // Mouse tracking for custom cursor and coordinate readout
  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setCursorPos({ x: e.clientX, y: e.clientY });
    };
    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  // Section Observer for active chapter
  useEffect(() => {
    const handleScroll = () => {
      const scrollPos = window.scrollY + window.innerHeight * 0.35;
      for (let i = CHAPTERS.length - 1; i >= 0; i--) {
        const el = document.getElementById(CHAPTERS[i].id);
        if (el && el.offsetTop <= scrollPos) {
          setActiveChapter(CHAPTERS[i].label);
          break;
        }
      }
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  // Particle Canvas Simulation
  useEffect(() => {
    const canvas = particleCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId: number;
    let width = (canvas.width = canvas.parentElement?.clientWidth || 800);
    let height = (canvas.height = canvas.parentElement?.clientHeight || 500);

    const handleResize = () => {
      if (!canvas.parentElement) return;
      width = canvas.width = canvas.parentElement.clientWidth;
      height = canvas.height = canvas.parentElement.clientHeight;
    };
    window.addEventListener('resize', handleResize);

    // Generate organic specimen particles
    const particleCount = 75;
    const particles = Array.from({ length: particleCount }).map(() => ({
      x: width * 0.5 + (Math.random() - 0.5) * 280,
      y: height * 0.5 + (Math.random() - 0.5) * 280,
      originX: width * 0.5 + (Math.random() - 0.5) * 280,
      originY: height * 0.5 + (Math.random() - 0.5) * 280,
      vx: (Math.random() - 0.5) * 0.8,
      vy: (Math.random() - 0.5) * 0.8,
      size: Math.random() * 2.2 + 0.8,
      alpha: Math.random() * 0.6 + 0.2,
      color: Math.random() > 0.4 ? '#4A6741' : '#B8860B',
    }));

    const render = () => {
      ctx.clearRect(0, 0, width, height);

      // Draw faint interconnecting biological threads
      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const dx = particles[i].x - particles[j].x;
          const dy = particles[i].y - particles[j].y;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < 65) {
            ctx.beginPath();
            ctx.moveTo(particles[i].x, particles[i].y);
            ctx.lineTo(particles[j].x, particles[j].y);
            ctx.strokeStyle = `rgba(101, 113, 90, ${0.18 * (1 - dist / 65)})`;
            ctx.lineWidth = 0.75;
            ctx.stroke();
          }
        }
      }

      // Draw and update particles
      particles.forEach((p) => {
        p.x += p.vx;
        p.y += p.vy;

        // Soft elastic pull back toward specimen center
        const dx = p.originX - p.x;
        const dy = p.originY - p.y;
        p.vx += dx * 0.002;
        p.vy += dy * 0.002;
        p.vx *= 0.98;
        p.vy *= 0.98;

        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fillStyle = p.color;
        ctx.globalAlpha = p.alpha;
        ctx.fill();
        ctx.globalAlpha = 1;
      });

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  // Specimen inspection helper
  const handleSpecimenHover = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = ((e.clientX - rect.left) / rect.width) * 100;
    const relY = ((e.clientY - rect.top) / rect.height) * 100;
    setSpecimenCoords({ x: Math.round(relX), y: Math.round(relY) });

    // Dynamic anatomical zone detection
    if (relX > 32 && relX < 48 && relY > 18 && relY < 38) {
      setCursorRegion('ANOMALY: CONCENTRIC EARLY BLIGHT LESION (87% CONF)');
    } else if (relX > 25 && relX < 55 && relY > 12 && relY < 45) {
      setCursorRegion('ZONE: CHLOROTIC EXTENSION HALO');
    } else if (relY > 45 && relX > 40 && relX < 60) {
      setCursorRegion('STRUCTURE: PRIMARY VASCULAR BUNDLE (MIDRIB)');
    } else if (relY < 25) {
      setCursorRegion('MORPHOLOGY: APICAL FOLIAR TIP');
    } else if (relX < 30 || relX > 70) {
      setCursorRegion('MARGIN: SERRATED EPIDERMAL CUTICLE');
    } else {
      setCursorRegion('TISSUE: INTERVEINAL MESOPHYLL');
    }
  };

  // Launch transition into application
  const triggerAppTransition = () => {
    setIsTransitioningToApp(true);
    setTimeout(() => {
      navigate('/app/diagnose');
    }, 850);
  };

  return (
    <MotionConfig reducedMotion="user">
      <div className="min-h-screen bg-[#F2EFE7] text-[#11130F] selection:bg-[#263B2B] selection:text-[#F2EFE7] font-sans relative overflow-x-clip">
        
        {/* ============================================================== */}
        {/* CUSTOM SCIENTIFIC INSPECTION RETICLE (Desktop) */}
        {/* ============================================================== */}
        <div
          className="fixed pointer-events-none z-50 hidden lg:block transition-transform duration-75 ease-out"
          style={{
            transform: `translate3d(${cursorPos.x}px, ${cursorPos.y}px, 0)`,
            left: 0,
            top: 0,
          }}
        >
          {cursorReticle ? (
            <div className="-translate-x-1/2 -translate-y-1/2 flex flex-col items-center">
              {/* Scientific Crosshair Frame */}
              <div className="relative w-16 h-16 border border-[#263B2B]/60 flex items-center justify-center">
                {/* Corner Marks */}
                <div className="absolute -top-1 -left-1 w-2 h-2 border-t-2 border-l-2 border-[#263B2B]" />
                <div className="absolute -top-1 -right-1 w-2 h-2 border-t-2 border-r-2 border-[#263B2B]" />
                <div className="absolute -bottom-1 -left-1 w-2 h-2 border-b-2 border-l-2 border-[#263B2B]" />
                <div className="absolute -bottom-1 -right-1 w-2 h-2 border-b-2 border-r-2 border-[#263B2B]" />
                {/* Center Cross */}
                <div className="w-2.5 h-[1px] bg-[#A16D4D]" />
                <div className="h-2.5 w-[1px] bg-[#A16D4D] absolute" />
              </div>
              {/* Telemetry Tag */}
              <div className="mt-2 px-2 py-0.5 rounded bg-[#11130F] text-[#F2EFE7] font-mono text-[9px] tracking-wider uppercase whitespace-nowrap shadow-xl flex items-center gap-1.5 border border-[#263B2B]/30">
                <span className="w-1.5 h-1.5 rounded-full bg-[#A16D4D] animate-ping" />
                <span>{cursorRegion || `SPECIMEN 001 · X:${specimenCoords.x}% Y:${specimenCoords.y}%`}</span>
              </div>
            </div>
          ) : (
            <div className="w-2.5 h-2.5 rounded-full bg-[#11130F] -translate-x-1/2 -translate-y-1/2 border border-[#F2EFE7] shadow-sm" />
          )}
        </div>

        {/* ============================================================== */}
        {/* TRANSITION OVERLAY WHEN OPENING APP */}
        {/* ============================================================== */}
        <AnimatePresence>
          {isTransitioningToApp && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
              className="fixed inset-0 z-[100] bg-[#11130F] flex flex-col items-center justify-center p-8 select-none"
            >
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className="max-w-md w-full text-center space-y-4"
              >
                <div className="w-32 h-32 mx-auto rounded-xl overflow-hidden border border-[#A16D4D]/50 shadow-2xl relative">
                  <img src="/specimen_001.jpg" alt="Specimen Transferred" className="w-full h-full object-cover" />
                  <div className="absolute inset-0 bg-[#4A6741]/20 animate-pulse" />
                </div>
                <div className="font-mono text-xs text-[#65715A] space-y-1">
                  <p className="text-[#F2EFE7] font-semibold text-sm">TRANSFERRING SPECIMEN 001 TO INFERENCE ENGINE</p>
                  <p>MIGRATING RAW TENSORS · INITIALIZING VISION PIPELINE...</p>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* ============================================================== */}
        {/* PROGRESS LINE & CHAPTER HUD */}
        {/* ============================================================== */}
        <motion.div
          className="fixed top-0 left-0 right-0 h-[2px] bg-[#263B2B] origin-left z-40"
          style={{ scaleX }}
        />

        <div className="fixed bottom-6 right-6 z-40 hidden sm:flex items-center gap-3 px-3.5 py-1.5 rounded-full bg-[#F2EFE7]/85 backdrop-blur-md border border-[#11130F]/10 shadow-sm text-[11px] font-mono tracking-wider">
          <span className="w-1.5 h-1.5 rounded-full bg-[#263B2B] animate-pulse" />
          <span className="text-[#11130F] font-semibold">{activeChapter}</span>
        </div>

        {/* ============================================================== */}
        {/* MINIMAL SCIENTIFIC NAVIGATION */}
        {/* ============================================================== */}
        <header className="fixed top-0 left-0 right-0 z-30 bg-[#F2EFE7]/80 backdrop-blur-md border-b border-[#11130F]/10">
          <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
            <Link to="/" className="flex items-center gap-3 group">
              <div className="w-6 h-6 rounded border border-[#11130F] flex items-center justify-center font-serif font-bold text-xs bg-[#11130F] text-[#F2EFE7] group-hover:bg-[#263B2B] transition-colors">
                PD
              </div>
              <span className="font-serif text-lg tracking-tight font-semibold">PlantDoc AI</span>
              <span className="text-[10px] font-mono text-[#65715A] border border-[#65715A]/30 px-1.5 py-0.2 rounded-full hidden sm:inline-block">
                SPECIMEN LAB
              </span>
            </Link>

            <nav className="hidden md:flex items-center gap-7 text-xs font-mono uppercase tracking-widest text-[#11130F]/70">
              <a href="#ch-photograph" className="hover:text-[#11130F] transition-colors">Specimen</a>
              <a href="#ch-segmentation" className="hover:text-[#11130F] transition-colors">Segmentation</a>
              <a href="#ch-diagnosis" className="hover:text-[#11130F] transition-colors">Evidence</a>
              <a href="#ch-timeline" className="hover:text-[#11130F] transition-colors">Timeline</a>
              <a href="#ch-solutions" className="hover:text-[#11130F] transition-colors">Solutions</a>
              <a href="#ch-observatory" className="hover:text-[#11130F] transition-colors">Observatory</a>
            </nav>

            <div className="flex items-center gap-3">
              <Link
                to="/login"
                className="text-xs font-mono uppercase tracking-wider text-[#11130F]/70 hover:text-[#11130F] px-2.5 py-1 hidden sm:inline-block"
              >
                Sign In
              </Link>
              <button
                onClick={triggerAppTransition}
                className="px-4 py-2 text-xs font-mono uppercase tracking-wider bg-[#11130F] text-[#F2EFE7] rounded hover:bg-[#263B2B] transition-colors flex items-center gap-1.5 shadow-sm cursor-pointer"
              >
                <span>Open PlantDoc</span>
                <ArrowRight size={13} />
              </button>
            </div>
          </div>
        </header>

        {/* ============================================================== */}
        {/* 1. HERO — THE LIVING SPECIMEN (SPATIAL TYPOGRAPHY & PROTAGONIST) */}
        {/* ============================================================== */}
        {/* ============================================================== */}
        {/* 1. HERO — THE LIVING SPECIMEN (PINNED SCROLL REVEAL) */}
        {/* ============================================================== */}
        <section
          ref={heroContainerRef}
          id="ch-photograph"
          className="relative h-[220vh] w-full"
        >
          <div className="sticky top-0 h-screen w-full pt-20 pb-6 px-6 max-w-7xl mx-auto flex flex-col justify-between overflow-hidden">
            {/* Scientific Telemetry Bar */}
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#11130F]/15 pb-3 text-xs font-mono text-[#65715A]">
              <div className="flex items-center gap-6">
                <span>[PRIMARY PROTAGONIST: SPECIMEN 001]</span>
                <span className="hidden sm:inline">TAXON: SOLANUM LYCOPERSICUM</span>
                <span className="hidden md:inline">PATHOLOGY: ALTERNARIA COMPLEX</span>
              </div>
              <div className="flex items-center gap-4">
                <span>RESOLUTION: 4032 × 3024 RAW</span>
                <span className="text-[#263B2B] font-semibold">● CALIBRATED</span>
              </div>
            </div>

            {/* SPATIAL SPECIMEN COMPOSITION */}
            <div className="relative my-4 sm:my-6 flex items-center justify-center min-h-[60vh] sm:min-h-[66vh] w-full">
              {/* 1. BEHIND-THE-PHOTO TYPOGRAPHY LAYER (Z-0) — Active at Top of Page */}
              <motion.div
                style={{
                  y: yLook,
                  opacity: textBehindOpacity,
                  scale: textBehindScale,
                }}
                className="absolute -top-4 sm:-top-10 left-0 right-0 z-0 pointer-events-none select-none"
              >
                <h1 className="text-[17vw] sm:text-[19vw] font-serif font-light text-[#11130F] tracking-tighter leading-none text-left pl-2 sm:pl-8 opacity-90 drop-shadow-sm">
                  LOOK
                </h1>
              </motion.div>

              <motion.div
                style={{
                  y: yCloser,
                  opacity: textBehindOpacity,
                  scale: textBehindScale,
                }}
                className="absolute -bottom-4 sm:-bottom-12 left-0 right-0 z-0 pointer-events-none select-none text-right pr-2 sm:pr-8"
              >
                <h1 className="text-[17vw] sm:text-[19vw] font-serif font-light text-[#11130F] tracking-tighter leading-none opacity-90 drop-shadow-sm">
                  CLOSER.
                </h1>
              </motion.div>

              {/* 2. THE PROTAGONIST LEAF (CENTER STAGE, Z-10) */}
              <div
                className="relative z-10 w-full max-w-2xl aspect-[4/3] rounded-2xl overflow-hidden shadow-2xl border border-[#11130F]/20 group cursor-crosshair bg-[#171612]"
                onMouseEnter={() => setCursorReticle(true)}
                onMouseLeave={() => setCursorReticle(false)}
                onMouseMove={handleSpecimenHover}
              >
                <img
                  src="/specimen_001.jpg"
                  alt="Living Solanum lycopersicum specimen leaf"
                  className="w-full h-full object-cover transform transition-transform duration-700 group-hover:scale-105"
                />

                {/* Dynamic Laser Scanning Line across the specimen */}
                <div className="absolute inset-x-0 h-[2px] bg-gradient-to-r from-transparent via-[#4A6741] to-transparent shadow-[0_0_12px_#4A6741] animate-laser-sweep pointer-events-none" />

                {/* Spatial Anomaly Callout Beacon on early blight concentric rings */}
                <div className="absolute top-[28%] left-[40%] -translate-x-1/2 -translate-y-1/2 pointer-events-none">
                  <span className="relative flex h-6 w-6">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#A16D4D] opacity-75" />
                    <span className="relative inline-flex rounded-full h-6 w-6 border border-[#A16D4D] items-center justify-center text-[8px] font-mono text-[#F2EFE7] bg-[#11130F]/80">
                      !
                    </span>
                  </span>
                </div>

                {/* In-specimen corner metadata overlay */}
                <div className="absolute bottom-4 left-4 bg-[#11130F]/85 backdrop-blur-sm text-[#F2EFE7] px-3 py-1.5 rounded font-mono text-[10px] tracking-wider border border-[#F2EFE7]/10 pointer-events-none">
                  <span className="text-[#65715A]">SPECIMEN 001 // </span>
                  <span className="text-[#A16D4D] font-bold">SOLANACEAE LESION PINPOINTED</span>
                </div>
              </div>

              {/* 3. FOREGROUND TYPOGRAPHY LAYER (Z-50) — Emerges Fully in Front Before Page Scrolls Away! */}
              <motion.div
                style={{
                  opacity: textFrontOpacity,
                  scale: textFrontScale,
                  y: textFrontY,
                }}
                className="absolute inset-0 flex flex-col justify-between pointer-events-none select-none z-50"
              >
                {/* "LOOK" Floating In Front in Whitish Color */}
                <div className="text-left pl-2 sm:pl-8 -top-4 sm:-top-10 relative flex items-baseline gap-3">
                  <h1 className="text-[17vw] sm:text-[19vw] font-serif font-light text-[#F2EFE7] tracking-tighter leading-none drop-shadow-[0_8px_32px_rgba(0,0,0,0.95)] [-webkit-text-stroke:1px_rgba(17,19,15,0.4)]">
                    LOOK
                  </h1>
                  <span className="hidden md:inline-block px-2 py-0.5 rounded bg-[#11130F] text-[#F2EFE7] font-mono text-[9px] uppercase tracking-wider border border-[#A16D4D]/40 shadow-lg">
                    DEPTH: FOREGROUND
                  </span>
                </div>

                {/* "CLOSER." Floating In Front in Whitish Color */}
                <div className="text-right pr-2 sm:pr-8 -bottom-4 sm:-bottom-12 relative">
                  <h1 className="text-[17vw] sm:text-[19vw] font-serif font-light text-[#F2EFE7] tracking-tighter leading-none drop-shadow-[0_8px_36px_rgba(0,0,0,0.95)] [-webkit-text-stroke:1px_rgba(17,19,15,0.4)]">
                    CLOSER.
                  </h1>
                </div>
              </motion.div>

              {/* Editorial Caption Tag */}
              <div className="absolute bottom-2 sm:bottom-4 right-4 sm:right-10 z-20 pointer-events-none max-w-xs text-right hidden sm:block">
                <span className="font-mono text-[10px] uppercase tracking-widest text-[#65715A] block">
                  SCENE 01 / PROTAGONIST
                </span>
                <p className="font-serif text-lg italic text-[#11130F] mt-0.5 leading-snug">
                  "See the plant. Understand the change."
                </p>
              </div>
            </div>

            {/* Bottom Narrative Anchor & Scroll Pin Cue */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-3 border-t border-[#11130F]/15 text-xs font-mono text-[#65715A]">
              <div className="flex items-center gap-6">
                <div>
                  <span className="text-[#11130F] font-bold block mb-0.5">01 / BOTANICAL SUBJECT</span>
                  <p className="text-[11px]">Primary specimen: Solanum lycopersicum</p>
                </div>
                <div className="hidden md:block">
                  <span className="text-[#11130F] font-bold block mb-0.5">02 / INTERACTION</span>
                  <p className="text-[11px]">Scroll pins hero until text emerges fully</p>
                </div>
              </div>

              {/* Interactive Scroll Cue */}
              <motion.div
                style={{ opacity: cueOpacity }}
                className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-wider text-[#A16D4D] bg-[#A16D4D]/10 px-3 py-1 rounded-full border border-[#A16D4D]/20 self-start sm:self-auto"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-[#A16D4D] animate-ping" />
                <span>Scroll to bring text in front ↓</span>
              </motion.div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 2. COMPUTER VISION & SCANNING */}
        {/* ============================================================== */}
        <section id="ch-cv" className="py-24 px-6 max-w-7xl mx-auto border-t border-[#11130F]/10">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            {/* Left Narrative */}
            <div className="lg:col-span-5 space-y-6">
              <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                02 / COMPUTER VISION
              </span>
              <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#11130F] leading-tight">
                A plant is more than a photograph.
              </h2>
              <p className="text-sm text-[#11130F]/70 leading-relaxed font-sans">
                The optical image is ingested and immediately parsed through an adaptive illumination normalizer.
                The system detects green tissue pigmentation, separates foreground chloroplast activity from the background matrix,
                and computes edge sharpness to ensure diagnostic fidelity.
              </p>

              {/* Real-time CV Pipeline Parameters */}
              <div className="font-mono text-xs space-y-2.5 pt-4 border-t border-[#11130F]/15">
                <div className="flex justify-between py-1 border-b border-[#11130F]/10">
                  <span className="text-[#65715A]">SHARPNESS LAPLACIAN VAR</span>
                  <span className="font-semibold text-[#11130F]">842.1 (HIGH FIDELITY)</span>
                </div>
                <div className="flex justify-between py-1 border-b border-[#11130F]/10">
                  <span className="text-[#65715A]">EXPOSURE NORMALIZATION</span>
                  <span className="font-semibold text-[#263B2B]">CALIBRATED D65</span>
                </div>
                <div className="flex justify-between py-1 border-b border-[#11130F]/10">
                  <span className="text-[#65715A]">PLANT REGION PROBABILITY</span>
                  <span className="font-semibold text-[#263B2B]">99.4% CONFIDENT</span>
                </div>
              </div>
            </div>

            {/* Right CV Spectral Scan Demonstration */}
            <div className="lg:col-span-7 relative">
              <div className="relative aspect-[4/3] rounded-xl overflow-hidden border border-[#11130F]/20 shadow-xl bg-[#11130F]">
                {/* Desaturated Specimen Image with Spectral Filter */}
                <img
                  src="/specimen_001.jpg"
                  alt="Computer vision spectral scan"
                  className="w-full h-full object-cover filter grayscale contrast-125 opacity-80"
                />

                {/* Laser scanline */}
                <div className="absolute inset-0 bg-gradient-to-b from-transparent via-[#4A6741]/25 to-transparent animate-laser-sweep pointer-events-none" />

                {/* Spatial Detection Bounding Overlay */}
                <div className="absolute top-[12%] left-[16%] right-[16%] bottom-[12%] border border-dashed border-[#65715A] pointer-events-none">
                  <div className="absolute -top-3 left-2 bg-[#11130F] text-[#F2EFE7] px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider">
                    ROI // PLANT_ORGAN_BOUNDS
                  </div>
                  <div className="absolute -bottom-3 right-2 bg-[#11130F] text-[#A16D4D] px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider font-bold">
                    64.2% OCCUPANCY
                  </div>
                </div>

                {/* Live Tracking Crosshairs */}
                <div className="absolute top-[28%] left-[40%] w-8 h-8 -translate-x-1/2 -translate-y-1/2 border border-[#A16D4D] pointer-events-none">
                  <span className="absolute -top-4 -left-2 text-[8px] font-mono text-[#A16D4D] bg-[#11130F] px-1">
                    TARGET_RING_FOCUS
                  </span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 3. CONTOUR SEGMENTATION (ISOLATION) */}
        {/* ============================================================== */}
        <section id="ch-segmentation" className="py-24 px-6 bg-[#11130F] text-[#F2EFE7] relative">
          <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            {/* Visual Isolation on Dark Carbon */}
            <div className="lg:col-span-7 relative">
              <div className="relative aspect-[4/3] rounded-xl overflow-hidden border border-[#F2EFE7]/15 shadow-2xl bg-black">
                <img
                  src="/specimen_001.jpg"
                  alt="Isolated plant specimen segmentation"
                  className="w-full h-full object-cover filter contrast-125"
                  style={{
                    clipPath: 'polygon(50% 5%, 82% 28%, 94% 54%, 78% 78%, 56% 96%, 44% 96%, 22% 78%, 6% 54%, 18% 28%)',
                  }}
                />

                {/* Animated SVG Contour Tracing the Perimeter */}
                <svg className="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 100 100" preserveAspectRatio="none">
                  <polygon
                    points="50,5 82,28 94,54 78,78 56,96 44,96 22,78 6,54 18,28"
                    fill="none"
                    stroke="#A16D4D"
                    strokeWidth="0.8"
                    strokeDasharray="4 2"
                    className="animate-pulse"
                  />
                </svg>

                {/* Spatial isolation badge */}
                <div className="absolute top-4 left-4 bg-black/80 px-2.5 py-1 rounded font-mono text-[10px] text-[#F2EFE7] border border-[#F2EFE7]/20">
                  <span className="text-[#65715A]">SEGMENTATION // </span>
                  <span className="text-[#A16D4D]">2,418 VERTICES TRACED</span>
                </div>
              </div>
            </div>

            {/* Right Narrative */}
            <div className="lg:col-span-5 space-y-6">
              <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                03 / SEGMENTATION
              </span>
              <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#F2EFE7] leading-tight">
                Isolate the organism from the noise.
              </h2>
              <p className="text-sm text-[#F2EFE7]/70 leading-relaxed font-sans">
                Real farm and garden photographs contain mulch, soil, stakes, and intrusive fingers.
                PlantDoc’s semantic segmenter isolates the active foliar contour with sub-pixel precision.
                Every subsequent diagnostic weight evaluates only true biological tissue.
              </p>

              <div className="p-4 rounded-lg bg-[#F2EFE7]/5 border border-[#F2EFE7]/10 font-mono text-xs space-y-2">
                <div className="flex justify-between text-[#65715A]">
                  <span>BACKGROUND NOISE SUPPRESSION</span>
                  <span className="text-[#263B2B] font-bold">100.0%</span>
                </div>
                <div className="flex justify-between text-[#65715A]">
                  <span>DICE COEFFICIENT</span>
                  <span className="text-[#F2EFE7] font-bold">0.942</span>
                </div>
                <div className="flex justify-between text-[#65715A]">
                  <span>FOLIAR PERIMETER</span>
                  <span className="text-[#A16D4D] font-bold">CONTINUOUS CLOSED POLYGON</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 4. THE IMAGE BECOMES DATA (SPATIAL CALLOUTS) */}
        {/* ============================================================== */}
        <section id="ch-data" className="py-24 px-6 max-w-7xl mx-auto border-t border-[#11130F]/10">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
              04 / THE IMAGE BECOMES DATA
            </span>
            <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#11130F]">
              From pixels to anatomical vectors.
            </h2>
            <p className="text-sm text-[#11130F]/70 font-sans">
              The leaf is no longer just pixels. The network maps physical structures into feature tensors.
            </p>
          </div>

          <div className="relative max-w-4xl mx-auto aspect-[16/10] rounded-xl overflow-hidden border border-[#11130F]/20 shadow-2xl bg-[#11130F]">
            <img src="/specimen_001.jpg" alt="Botanical data transformation" className="w-full h-full object-cover opacity-80" />

            {/* Geometric Coordinate Grid */}
            <div className="absolute inset-0 specimen-grid-dark opacity-40 pointer-events-none" />

            {/* Spatial Pin 1: Apical Tip */}
            <div className="absolute top-[18%] left-[48%] -translate-x-1/2 flex items-center gap-2 group">
              <div className="w-2.5 h-2.5 rounded-full bg-[#263B2B] border border-[#F2EFE7] animate-ping" />
              <div className="bg-[#11130F]/90 text-[#F2EFE7] px-2.5 py-1 rounded border border-[#263B2B]/50 font-mono text-[10px]">
                <span className="text-[#65715A]">BLADE TISSUE: </span>
                <span className="font-bold text-[#F2EFE7]">98.4%</span>
              </div>
            </div>

            {/* Spatial Pin 2: Midrib Vein */}
            <div className="absolute top-[62%] left-[58%] -translate-x-1/2 flex items-center gap-2 group">
              <div className="w-2.5 h-2.5 rounded-full bg-[#65715A] border border-[#F2EFE7]" />
              <div className="bg-[#11130F]/90 text-[#F2EFE7] px-2.5 py-1 rounded border border-[#65715A]/50 font-mono text-[10px]">
                <span className="text-[#65715A]">VASCULAR MIDRIB: </span>
                <span className="font-bold text-[#F2EFE7]">95.7%</span>
              </div>
            </div>

            {/* Spatial Pin 3: Target Ring Lesion Focus */}
            <div className="absolute top-[30%] left-[38%] -translate-x-1/2 flex items-center gap-2 group">
              <div className="w-3 h-3 rounded-full bg-[#A16D4D] border-2 border-[#F2EFE7] animate-pulse" />
              <div className="bg-[#11130F]/95 text-[#F2EFE7] px-3 py-1.5 rounded border border-[#A16D4D] font-mono text-[10px] shadow-lg">
                <span className="text-[#A16D4D] font-bold">PATHOLOGY FOCUS: </span>
                <span className="text-[#F2EFE7]">ALTERNARIA (91.4%)</span>
              </div>
            </div>

            {/* Spatial Pin 4: Epicuticular Wax Margin */}
            <div className="absolute top-[52%] left-[18%] -translate-x-1/2 flex items-center gap-2 group">
              <div className="w-2 h-2 rounded-full bg-[#263B2B] border border-[#F2EFE7]" />
              <div className="bg-[#11130F]/90 text-[#F2EFE7] px-2.5 py-1 rounded border border-[#263B2B]/50 font-mono text-[10px]">
                <span className="text-[#65715A]">SERRATED MARGIN: </span>
                <span className="font-bold text-[#F2EFE7]">97.1%</span>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 5. PLANT VEINS — SIGNATURE VISUAL MOMENT */}
        {/* ============================================================== */}
        <section id="ch-veins" className="py-24 px-6 bg-[#171612] text-[#F2EFE7] relative overflow-hidden">
          <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            {/* Left Narrative */}
            <div className="lg:col-span-5 space-y-6">
              <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                05 / VASCULAR NETWORK
              </span>
              <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#F2EFE7] leading-tight">
                Biology meets the knowledge graph.
              </h2>
              <p className="text-sm text-[#F2EFE7]/70 leading-relaxed font-sans">
                Leaf veins conduct water and sugars through xylem and phloem. In PlantDoc, the extraction
                of this vascular hierarchy forms the bridge to our epidemiological knowledge network.
                As veins branch across the lamina, they transform into nodes of diagnostic inference.
              </p>

              <div className="font-mono text-xs space-y-2 text-[#65715A] border-t border-[#F2EFE7]/15 pt-4">
                <p>BIOLOGY → COMPUTER VISION → KNOWLEDGE GRAPH</p>
                <div className="flex gap-4 pt-2">
                  <span className="px-2.5 py-1 rounded bg-[#F2EFE7]/10 text-[#F2EFE7]">PRIMARY MIDRIB</span>
                  <span className="px-2.5 py-1 rounded bg-[#F2EFE7]/10 text-[#F2EFE7]">SECONDARY VEINS</span>
                  <span className="px-2.5 py-1 rounded bg-[#A16D4D]/20 text-[#A16D4D] border border-[#A16D4D]/40">LESION INTERSECTION</span>
                </div>
              </div>
            </div>

            {/* Right Illuminated Venation Network */}
            <div className="lg:col-span-7 relative">
              <div className="relative aspect-[4/3] rounded-xl overflow-hidden border border-[#F2EFE7]/15 shadow-2xl bg-black">
                <img
                  src="/specimen_001.jpg"
                  alt="Botanical vascular network"
                  className="w-full h-full object-cover filter brightness-50 contrast-150"
                />

                {/* SVG Glowing Vein Network Layer */}
                <svg className="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 100 100">
                  {/* Central Main Midrib */}
                  <path
                    d="M 52 95 Q 50 65 46 35 Q 43 18 42 6"
                    fill="none"
                    stroke="#4A6741"
                    strokeWidth="1.8"
                    className="animate-vein-pulse"
                  />
                  {/* Secondary lateral veins */}
                  <path
                    d="M 50 78 Q 65 72 82 66"
                    fill="none"
                    stroke="#65715A"
                    strokeWidth="1.2"
                    strokeDasharray="2 1"
                    className="animate-vein-pulse"
                  />
                  <path
                    d="M 48 62 Q 30 56 16 52"
                    fill="none"
                    stroke="#65715A"
                    strokeWidth="1.2"
                    strokeDasharray="2 1"
                    className="animate-vein-pulse"
                  />
                  <path
                    d="M 47 48 Q 64 42 76 34"
                    fill="none"
                    stroke="#65715A"
                    strokeWidth="1.2"
                    strokeDasharray="2 1"
                    className="animate-vein-pulse"
                  />
                  {/* Vein terminating into early blight lesion */}
                  <path
                    d="M 46 36 Q 40 32 38 28"
                    fill="none"
                    stroke="#A16D4D"
                    strokeWidth="1.6"
                    className="animate-pulse"
                  />
                </svg>

                {/* Illuminated Vein Signal Node */}
                <div className="absolute top-[28%] left-[38%] w-4 h-4 rounded-full bg-[#A16D4D] animate-ping pointer-events-none" />

                <div className="absolute bottom-4 right-4 bg-black/80 px-3 py-1.5 rounded font-mono text-[10px] text-[#F2EFE7] border border-[#F2EFE7]/15">
                  <span>ACTIVE VASCULAR TENSOR: </span>
                  <span className="text-[#4A6741] font-bold">14 INTERSECTION NODES</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 6. PLANT / NON-PLANT INTELLIGENCE (DECISION TREE) */}
        {/* ============================================================== */}
        <section id="ch-logic" className="py-24 px-6 max-w-7xl mx-auto border-t border-[#11130F]/10">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
              06 / PLANT / NON-PLANT INTELLIGENCE
            </span>
            <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#11130F]">
              Intelligence means knowing when not to guess.
            </h2>
            <p className="text-sm text-[#11130F]/70 font-sans">
              Unlike generic AI tools that classify coffee mugs or shoe soles as tomato blight,
              PlantDoc implements a rigorous 3-tier capability resolver.
            </p>

            {/* Interactive Scenario Buttons */}
            <div className="flex flex-wrap justify-center gap-3 pt-6">
              <button
                onClick={() => setDecisionCase('confident')}
                className={`px-4 py-2 rounded text-xs font-mono tracking-wider transition-all cursor-pointer ${
                  decisionCase === 'confident'
                    ? 'bg-[#11130F] text-[#F2EFE7] shadow-md'
                    : 'bg-[#F2EFE7] text-[#11130F] border border-[#11130F]/20'
                }`}
              >
                Case A: Supported Crop (Tomato)
              </button>
              <button
                onClick={() => setDecisionCase('uncertain')}
                className={`px-4 py-2 rounded text-xs font-mono tracking-wider transition-all cursor-pointer ${
                  decisionCase === 'uncertain'
                    ? 'bg-[#11130F] text-[#F2EFE7] shadow-md'
                    : 'bg-[#F2EFE7] text-[#11130F] border border-[#11130F]/20'
                }`}
              >
                Case B: Rare Flora (Taxon Only)
              </button>
              <button
                onClick={() => setDecisionCase('nonplant')}
                className={`px-4 py-2 rounded text-xs font-mono tracking-wider transition-all cursor-pointer ${
                  decisionCase === 'nonplant'
                    ? 'bg-[#11130F] text-[#F2EFE7] shadow-md'
                    : 'bg-[#F2EFE7] text-[#11130F] border border-[#11130F]/20'
                }`}
              >
                Case C: Non-Plant / Artifact
              </button>
            </div>
          </div>

          {/* Dynamic Decision Tree Visualization */}
          <div className="max-w-4xl mx-auto p-8 rounded-2xl bg-white border border-[#11130F]/10 shadow-xl font-mono text-xs">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-center">
              {/* Step 1: Input */}
              <div className="p-4 rounded border border-[#11130F]/15 bg-[#F2EFE7]/50 text-center space-y-1">
                <span className="text-[10px] text-[#65715A]">INPUT STEP</span>
                <p className="font-bold text-[#11130F]">
                  {decisionCase === 'confident' && 'Tomato Leaf Photo'}
                  {decisionCase === 'uncertain' && 'Wild Forest Fern'}
                  {decisionCase === 'nonplant' && 'Ceramic Coffee Mug'}
                </p>
              </div>

              {/* Step 2: Plant Detection Gate */}
              <div className="p-4 rounded border border-[#11130F]/15 bg-[#F2EFE7]/50 text-center space-y-1">
                <span className="text-[10px] text-[#65715A]">VISION GATE</span>
                <p className={`font-bold ${decisionCase === 'nonplant' ? 'text-[#A16D4D]' : 'text-[#263B2B]'}`}>
                  {decisionCase === 'nonplant' ? 'NON-PLANT (99.8%)' : 'PLANT DETECTED (YES)'}
                </p>
              </div>

              {/* Step 3: Taxonomy & Scope Resolver */}
              <div className="p-4 rounded border border-[#11130F]/15 bg-[#F2EFE7]/50 text-center space-y-1">
                <span className="text-[10px] text-[#65715A]">TAXONOMY CHECK</span>
                <p className="font-bold text-[#11130F]">
                  {decisionCase === 'confident' && 'Solanum lycopersicum'}
                  {decisionCase === 'uncertain' && 'Polypodiopsida (General)'}
                  {decisionCase === 'nonplant' && 'TERMINATED'}
                </p>
              </div>

              {/* Step 4: Diagnostic Outcome */}
              <div
                className={`p-4 rounded border text-center space-y-1 ${
                  decisionCase === 'confident'
                    ? 'bg-[#263B2B] text-[#F2EFE7] border-[#263B2B]'
                    : decisionCase === 'uncertain'
                    ? 'bg-[#65715A] text-[#F2EFE7] border-[#65715A]'
                    : 'bg-[#A16D4D] text-[#F2EFE7] border-[#A16D4D]'
                }`}
              >
                <span className="text-[10px] opacity-80">FINAL OUTCOME</span>
                <p className="font-bold">
                  {decisionCase === 'confident' && 'PATHOLOGY SUPPORTED'}
                  {decisionCase === 'uncertain' && 'DIAGNOSIS WITHHELD'}
                  {decisionCase === 'nonplant' && 'OUT-OF-DOMAIN REJECTED'}
                </p>
              </div>
            </div>

            {/* Explanation box */}
            <div className="mt-6 p-4 rounded bg-[#F2EFE7] text-[#11130F]/80 text-xs border border-[#11130F]/10">
              {decisionCase === 'confident' && (
                <p>
                  <strong>Result:</strong> Confirmed agricultural crop within PlantDoc's primary pathology matrix.
                  Full Grad-CAM interpretation and bio-management protocols unlocked.
                </p>
              )}
              {decisionCase === 'uncertain' && (
                <p>
                  <strong>Honest Uncertainty:</strong> Species identified taxonomically, but specific disease models are withheld.
                  User is guided to horticultural care and general foliar hygiene rather than hallucinated chemical sprays.
                </p>
              )}
              {decisionCase === 'nonplant' && (
                <p>
                  <strong>Zero False Hallucination:</strong> System detects absence of chloroplast structures and rejects inference.
                  No spurious disease scores are returned.
                </p>
              )}
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 7. DIAGNOSIS & CALIBRATED ANOMALY */}
        {/* ============================================================== */}
        <section id="ch-diagnosis" className="py-24 px-6 max-w-7xl mx-auto border-t border-[#11130F]/10">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            {/* Left Diagnostic Dossier */}
            <div className="lg:col-span-5 space-y-6">
              <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                07 / DIAGNOSIS & EVIDENCE
              </span>
              <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#11130F] leading-tight">
                Early Blight.
                <br />
                <span className="text-[#A16D4D] font-italic">Alternaria solani.</span>
              </h2>
              <p className="text-sm text-[#11130F]/70 leading-relaxed font-sans">
                The visual evidence isolates a distinct 18.7% foliar lesion.
                Notice the concentric rings with a surrounding chlorotic yellow halo—the hallmark morphological signature of Early Blight.
              </p>

              <div className="grid grid-cols-2 gap-4 font-mono text-xs pt-4 border-t border-[#11130F]/15">
                <div className="p-3 bg-white rounded border border-[#11130F]/10">
                  <span className="text-[#65715A] block">CALIBRATED CONFIDENCE</span>
                  <span className="text-xl font-bold text-[#11130F]">87.0%</span>
                </div>
                <div className="p-3 bg-white rounded border border-[#11130F]/10">
                  <span className="text-[#65715A] block">AFFECTED SURFACE</span>
                  <span className="text-xl font-bold text-[#A16D4D]">18.7%</span>
                </div>
              </div>
            </div>

            {/* Right Detailed Diagnostic Heatmap Overlay */}
            <div className="lg:col-span-7 relative">
              <div className="relative aspect-[4/3] rounded-xl overflow-hidden border border-[#11130F]/20 shadow-2xl bg-black">
                <img src="/specimen_001.jpg" alt="Tomato leaf diagnosis" className="w-full h-full object-cover" />

                {/* Jet Heatmap Glow directly over the concentric rings */}
                <div
                  className="absolute top-[28%] left-[40%] w-36 h-36 -translate-x-1/2 -translate-y-1/2 rounded-full pointer-events-none mix-blend-screen filter blur-md opacity-80"
                  style={{
                    background: 'radial-gradient(circle, rgba(161, 109, 77, 0.9) 0%, rgba(184, 134, 11, 0.6) 45%, rgba(74, 103, 65, 0.2) 80%, transparent 100%)',
                  }}
                />

                {/* Vector Ring Callout */}
                <div className="absolute top-[28%] left-[40%] -translate-x-1/2 -translate-y-1/2 w-20 h-20 rounded-full border-2 border-[#F2EFE7] pointer-events-none animate-pulse" />

                <div className="absolute bottom-4 left-4 bg-[#11130F]/90 text-[#F2EFE7] px-3 py-1.5 rounded font-mono text-[10px] border border-[#F2EFE7]/15">
                  <span className="text-[#A16D4D] font-bold">FOCAL LESION DETECTED // </span>
                  <span>CONCENTRIC RINGS WITH CHLOROTIC HALO</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 8. GRAD-CAM / EVIDENCE EXPERIENCE (CINEMATIC SPLITTER) */}
        {/* ============================================================== */}
        <section id="ch-gradcam" className="py-24 px-6 bg-[#11130F] text-[#F2EFE7] border-t border-[#F2EFE7]/10">
          <div className="max-w-7xl mx-auto">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-12">
              <div className="space-y-2">
                <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                  08 / GRAD-CAM EVIDENCE VIEWER
                </span>
                <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#F2EFE7]">
                  Drag to reveal machine attention.
                </h2>
              </div>
              <p className="text-xs font-mono text-[#65715A] max-w-xs">
                Drag the divider horizontally to peel back the raw photograph and expose convolutional layer activation tensors.
              </p>
            </div>

            {/* Interactive Splitter Component */}
            <div
              className="relative max-w-4xl mx-auto aspect-[16/10] rounded-xl overflow-hidden border border-[#F2EFE7]/20 select-none shadow-2xl cursor-ew-resize"
              onMouseMove={(e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                const pos = Math.max(5, Math.min(95, ((e.clientX - rect.left) / rect.width) * 100));
                setGradCamSplit(pos);
              }}
            >
              {/* Underneath Layer: Grad-CAM Attention Tensor Heatmap */}
              <div className="absolute inset-0 bg-black">
                <img
                  src="/specimen_001.jpg"
                  alt="Grad-CAM activation layer"
                  className="w-full h-full object-cover filter contrast-150 saturate-200"
                />
                <div
                  className="absolute inset-0 pointer-events-none mix-blend-color"
                  style={{
                    background: 'radial-gradient(circle at 40% 28%, #A16D4D 0%, #B8860B 35%, #263B2B 70%, #11130F 100%)',
                    opacity: 0.85,
                  }}
                />
                <div className="absolute top-4 left-4 bg-black/80 px-2.5 py-1 rounded font-mono text-[10px] text-[#A16D4D] border border-[#A16D4D]/40">
                  LAYER 02 // GRAD-CAM ATTENTION TENSORS
                </div>
              </div>

              {/* Overlaid Layer: Original Macro Photograph (Clipped by split) */}
              <div
                className="absolute inset-0 overflow-hidden"
                style={{ clipPath: `inset(0 ${100 - gradCamSplit}% 0 0)` }}
              >
                <img src="/specimen_001.jpg" alt="Original macro leaf" className="w-full h-full object-cover" />
                <div className="absolute top-4 left-4 bg-[#11130F]/80 px-2.5 py-1 rounded font-mono text-[10px] text-[#F2EFE7] border border-[#F2EFE7]/20">
                  LAYER 01 // RAW OPTICAL CAPTURE
                </div>
              </div>

              {/* Vertical Draggable Divider Hairline */}
              <div
                className="absolute top-0 bottom-0 w-[2px] bg-[#F2EFE7] shadow-[0_0_10px_rgba(255,255,255,0.8)] pointer-events-none"
                style={{ left: `${gradCamSplit}%` }}
              >
                <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-7 h-7 rounded-full bg-[#11130F] border border-[#F2EFE7] flex items-center justify-center text-[10px] font-mono text-[#F2EFE7] shadow-xl">
                  ↔
                </div>
              </div>
            </div>

            {/* Telemetry Bar below splitter */}
            <div className="max-w-4xl mx-auto mt-4 flex justify-between font-mono text-xs text-[#65715A]">
              <span>RAW SPECIMEN [{Math.round(gradCamSplit)}%]</span>
              <span>ATTENTION WEIGHT: 0.932 TENSOR ACTIVATION</span>
              <span>ATTENTION TENSORS [{100 - Math.round(gradCamSplit)}%]</span>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 9. "SHOW ME WHY" TYPOGRAPHIC MOMENT */}
        {/* ============================================================== */}
        <section className="py-24 px-6 bg-[#F2EFE7] border-t border-[#11130F]/10">
          <div className="max-w-5xl mx-auto text-center space-y-8">
            <h2 className="text-4xl sm:text-7xl font-serif font-light tracking-tight text-[#11130F] leading-tight">
              Don’t just give me the answer.
              <br />
              <span className="italic font-normal text-[#263B2B]">Show me why.</span>
            </h2>

            {/* Interactive Toggle Button */}
            <div className="inline-flex rounded-lg border border-[#11130F]/20 p-1 bg-white font-mono text-xs">
              <button
                onClick={() => setEvidenceMode('answer')}
                className={`px-5 py-2.5 rounded transition-all cursor-pointer ${
                  evidenceMode === 'answer' ? 'bg-[#11130F] text-[#F2EFE7] font-semibold' : 'text-[#11130F]/70'
                }`}
              >
                [01] THE ANSWER
              </button>
              <button
                onClick={() => setEvidenceMode('why')}
                className={`px-5 py-2.5 rounded transition-all cursor-pointer ${
                  evidenceMode === 'why' ? 'bg-[#263B2B] text-[#F2EFE7] font-semibold' : 'text-[#11130F]/70'
                }`}
              >
                [02] THE EVIDENCE (WHY)
              </button>
            </div>

            {/* Specimen Reaction Container */}
            <div className="relative max-w-2xl mx-auto aspect-[16/10] rounded-xl overflow-hidden border border-[#11130F]/20 shadow-xl bg-black">
              <img
                src="/specimen_001.jpg"
                alt="Evidence reaction"
                className={`w-full h-full object-cover transition-all duration-700 ${
                  evidenceMode === 'why' ? 'filter contrast-150 saturate-150' : 'filter brightness-95'
                }`}
              />

              {evidenceMode === 'answer' ? (
                <div className="absolute inset-0 bg-[#11130F]/60 flex flex-col items-center justify-center p-6 text-center text-[#F2EFE7]">
                  <span className="font-mono text-xs text-[#65715A] uppercase">CLINICAL CLASSIFICATION</span>
                  <h3 className="font-serif text-3xl font-semibold mt-1">Early Blight</h3>
                  <p className="font-mono text-xs text-[#263B2B] font-bold mt-2">CONFIDENCE: 87.0%</p>
                </div>
              ) : (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                  <div
                    className="absolute top-[28%] left-[40%] w-40 h-40 -translate-x-1/2 -translate-y-1/2 rounded-full mix-blend-screen filter blur-md opacity-90"
                    style={{
                      background: 'radial-gradient(circle, #A16D4D 0%, #B8860B 50%, transparent 80%)',
                    }}
                  />
                  <div className="absolute bottom-4 inset-x-4 bg-black/80 p-3 rounded font-mono text-xs text-[#F2EFE7] border border-[#A16D4D]/40 text-left">
                    <span className="text-[#A16D4D] font-bold">WHY: </span>
                    Concentric ring necrotic ridges + chlorotic halo on Solanaceae leaf tissue matches Alternaria solani morphological pattern.
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 10. PLANT TIMELINE & LONGITUDINAL DELTA */}
        {/* ============================================================== */}
        <section id="ch-timeline" className="py-24 px-6 max-w-7xl mx-auto border-t border-[#11130F]/10">
          <div className="max-w-3xl mb-12 space-y-3">
            <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
              09 / PLANT TIMELINE
            </span>
            <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#11130F]">
              A plant is not a single point in time.
            </h2>
            <p className="text-sm text-[#11130F]/70 font-sans">
              Plants are living, evolving organisms. PlantDoc monitors the same specimen across time
              to answer the critical agronomic question: <em>"What changed?"</em>
            </p>
          </div>

          {/* Timeline Scrubber */}
          <div className="flex flex-wrap gap-3 mb-8 font-mono text-xs">
            {[
              { day: 'DAY 01', title: 'Healthy Inoculation Baseline' },
              { day: 'DAY 08', title: 'Early Chlorotic Spotting' },
              { day: 'DAY 17', title: 'Active Concentric Target Lesion' },
              { day: 'DAY 31', title: 'Post-Treatment Arrest' },
            ].map((t, idx) => (
              <button
                key={t.day}
                onClick={() => setTimelineIndex(idx)}
                className={`px-4 py-2 rounded border transition-all cursor-pointer ${
                  timelineIndex === idx
                    ? 'bg-[#11130F] text-[#F2EFE7] border-[#11130F]'
                    : 'bg-white text-[#11130F] border-[#11130F]/20 hover:border-[#11130F]'
                }`}
              >
                <span className="font-bold">{t.day}</span> — <span className="opacity-70">{t.title}</span>
              </button>
            ))}
          </div>

          {/* Timeline Comparative Specimen Display */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center bg-white p-8 rounded-2xl border border-[#11130F]/10 shadow-lg">
            <div className="lg:col-span-7 relative aspect-[4/3] rounded-xl overflow-hidden border border-[#11130F]/20">
              <img
                src="/specimen_001.jpg"
                alt="Specimen evolution"
                className={`w-full h-full object-cover transition-all duration-700 ${
                  timelineIndex === 0
                    ? 'filter saturate-125 brightness-105'
                    : timelineIndex === 1
                    ? 'filter brightness-95'
                    : timelineIndex === 2
                    ? 'filter contrast-125'
                    : 'filter saturate-90 brightness-95'
                }`}
              />

              {/* Dynamic Lesion Marker depending on Day */}
              {timelineIndex > 0 && (
                <div
                  className="absolute top-[28%] left-[40%] -translate-x-1/2 -translate-y-1/2 rounded-full border border-[#A16D4D] pointer-events-none transition-all duration-500"
                  style={{
                    width: timelineIndex === 1 ? '30px' : timelineIndex === 2 ? '70px' : '55px',
                    height: timelineIndex === 1 ? '30px' : timelineIndex === 2 ? '70px' : '55px',
                    backgroundColor: timelineIndex === 3 ? 'rgba(74, 103, 65, 0.2)' : 'rgba(161, 109, 77, 0.2)',
                  }}
                />
              )}

              <div className="absolute top-4 left-4 bg-[#11130F]/90 text-[#F2EFE7] px-3 py-1 rounded font-mono text-[10px]">
                CHRONICLE // OBSERVATION 0{timelineIndex + 1}
              </div>
            </div>

            {/* Right Telemetry: What Changed? */}
            <div className="lg:col-span-5 space-y-4 font-mono text-xs">
              <span className="text-[#65715A] block uppercase tracking-wider">OBSERVED DELTA ANALYSIS</span>
              <div className="p-4 rounded bg-[#F2EFE7] space-y-2 border border-[#11130F]/10">
                <div className="flex justify-between">
                  <span className="text-[#65715A]">LESION EXPANSION:</span>
                  <span className="font-bold text-[#11130F]">
                    {timelineIndex === 0 && '0.0 mm (BASELINE)'}
                    {timelineIndex === 1 && '+1.8 mm (CHLOROSIS)'}
                    {timelineIndex === 2 && '+4.2 mm (CONCENTRIC)'}
                    {timelineIndex === 3 && 'ARRESTED (0.0 mm)'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#65715A]">CHLOROTIC SPREAD:</span>
                  <span className="font-bold text-[#A16D4D]">
                    {timelineIndex === 0 && '0.0%'}
                    {timelineIndex === 1 && '6.4%'}
                    {timelineIndex === 2 && '18.7%'}
                    {timelineIndex === 3 && '12.1% (HEALING)'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#65715A]">STATUS:</span>
                  <span className="font-bold text-[#263B2B]">
                    {timelineIndex === 0 && 'HEALTHY'}
                    {timelineIndex === 1 && 'MONITORING'}
                    {timelineIndex === 2 && 'TREATMENT REQUIRED'}
                    {timelineIndex === 3 && 'RECOVERY PROTOCOL'}
                  </span>
                </div>
              </div>
              <p className="text-xs text-[#11130F]/70 font-sans leading-relaxed">
                Notice: PlantDoc tracks observed physical differences without fabricating biological causality.
              </p>
            </div>
          </div>

          {/* Interactive Before / After Observation Comparator */}
          <div className="mt-12 p-8 rounded-2xl bg-white border border-[#11130F]/10 shadow-lg space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <span className="font-mono text-xs uppercase tracking-wider text-[#65715A] block">COMPARISON MODE</span>
                <h3 className="font-serif text-xl sm:text-2xl font-bold text-[#11130F]">
                  Observation 01 vs Observation 07
                </h3>
              </div>
              <span className="font-mono text-xs text-[#A16D4D] bg-[#A16D4D]/10 px-3 py-1 rounded font-semibold self-start sm:self-auto">
                DELTA: 3 LESION OUTLINES DETECTED
              </span>
            </div>

            <div
              className="relative aspect-[16/9] max-w-4xl mx-auto rounded-xl overflow-hidden border border-[#11130F]/20 select-none cursor-ew-resize bg-black"
              onMouseMove={(e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                const pos = Math.max(5, Math.min(95, ((e.clientX - rect.left) / rect.width) * 100));
                setComparatorSplit(pos);
              }}
            >
              {/* Observation 07 (Active Pathology) */}
              <div className="absolute inset-0">
                <img src="/specimen_001.jpg" alt="Observation 07" className="w-full h-full object-cover filter contrast-125" />
                <div className="absolute top-[28%] left-[40%] -translate-x-1/2 -translate-y-1/2 w-24 h-24 rounded-full border-2 border-[#A16D4D] animate-pulse pointer-events-none" />
                <div className="absolute top-4 right-4 bg-black/80 px-2.5 py-1 rounded font-mono text-[10px] text-[#A16D4D]">
                  OBSERVATION 07 (DAY 17)
                </div>
              </div>

              {/* Observation 01 (Baseline Healthy) - Clipped */}
              <div
                className="absolute inset-0 overflow-hidden"
                style={{ clipPath: `inset(0 ${100 - comparatorSplit}% 0 0)` }}
              >
                <img src="/specimen_001.jpg" alt="Observation 01" className="w-full h-full object-cover filter saturate-125 brightness-105" />
                <div className="absolute top-4 left-4 bg-black/80 px-2.5 py-1 rounded font-mono text-[10px] text-[#263B2B]">
                  OBSERVATION 01 (BASELINE)
                </div>
              </div>

              {/* Draggable Divider */}
              <div
                className="absolute top-0 bottom-0 w-[2px] bg-[#F2EFE7] shadow-[0_0_10px_rgba(255,255,255,0.8)] pointer-events-none"
                style={{ left: `${comparatorSplit}%` }}
              >
                <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-7 h-7 rounded-full bg-[#11130F] border border-[#F2EFE7] flex items-center justify-center text-[10px] font-mono text-[#F2EFE7] shadow-xl">
                  ↔
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 11. PLANTDOC SOLUTIONS & VIDEO DISCOVERY */}
        {/* ============================================================== */}
        <section id="ch-solutions" className="py-24 px-6 bg-[#11130F] text-[#F2EFE7] border-t border-[#F2EFE7]/10">
          <div className="max-w-7xl mx-auto space-y-12">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
              <div className="space-y-2">
                <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                  10 / PLANTDOC SOLUTIONS
                </span>
                <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#F2EFE7]">
                  Autonomous resource discovery.
                </h2>
              </div>
              <p className="text-xs font-mono text-[#65715A] max-w-sm">
                Diagnosis without action is useless. PlantDoc synthesizes contextual queries to discover verified scientific and practical guides.
              </p>
            </div>

            {/* 5 Scientific Action Pillars */}
            <div className="flex flex-wrap gap-3 font-mono text-xs">
              {(['manage', 'understand', 'identify', 'prevent', 'care'] as const).map((pillar) => (
                <button
                  key={pillar}
                  onClick={() => setSelectedSolutionPillar(pillar)}
                  className={`px-4 py-2 rounded uppercase tracking-wider transition-all cursor-pointer ${
                    selectedSolutionPillar === pillar
                      ? 'bg-[#A16D4D] text-[#F2EFE7] font-bold shadow-lg'
                      : 'bg-[#F2EFE7]/10 text-[#F2EFE7]/70 hover:bg-[#F2EFE7]/20'
                  }`}
                >
                  {pillar}
                </button>
              ))}
            </div>

            {/* Live Query Synthesis Box */}
            <div className="p-4 rounded-lg bg-[#F2EFE7]/5 border border-[#F2EFE7]/10 font-mono text-xs flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-2">
                <Search size={14} className="text-[#A16D4D]" />
                <span className="text-[#65715A]">SYNTHESIZED INTENT:</span>
                <span className="text-[#F2EFE7] font-semibold">
                  "Solanum lycopersicum early blight {selectedSolutionPillar} biological protocol"
                </span>
              </div>
              <span className="text-[10px] text-[#263B2B] bg-[#263B2B]/20 px-2 py-0.5 rounded font-bold">
                VERIFIED REAL SOURCES
              </span>
            </div>

            {/* Discovered Media Fragments (No Generic Cards) */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="p-6 rounded-xl bg-[#F2EFE7]/5 border border-[#F2EFE7]/10 space-y-4 hover:border-[#A16D4D]/50 transition-colors">
                <div className="relative aspect-video rounded overflow-hidden bg-black">
                  <img src="/specimen_001.jpg" alt="Video thumbnail" className="w-full h-full object-cover opacity-60" />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-10 h-10 rounded-full bg-[#A16D4D] flex items-center justify-center text-[#F2EFE7]">
                      <Play size={16} />
                    </div>
                  </div>
                  <span className="absolute bottom-2 right-2 bg-black/80 text-[#F2EFE7] font-mono text-[9px] px-1.5 py-0.5 rounded">
                    08:42
                  </span>
                </div>
                <div className="space-y-1">
                  <span className="font-mono text-[10px] text-[#A16D4D] block uppercase">UNIVERSITY EXTENSION GUIDE</span>
                  <h4 className="font-serif text-lg text-[#F2EFE7] leading-snug">
                    Identifying Alternaria Target Rings vs Septoria Leaf Spot
                  </h4>
                </div>
                <p className="text-xs text-[#F2EFE7]/60 font-sans">
                  Practical comparison of foliar concentric lesions and lower canopy air circulation techniques.
                </p>
              </div>

              <div className="p-6 rounded-xl bg-[#F2EFE7]/5 border border-[#F2EFE7]/10 space-y-4 hover:border-[#A16D4D]/50 transition-colors">
                <div className="relative aspect-video rounded overflow-hidden bg-black">
                  <img src="/specimen_001.jpg" alt="Video thumbnail" className="w-full h-full object-cover opacity-60" />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-10 h-10 rounded-full bg-[#263B2B] flex items-center justify-center text-[#F2EFE7]">
                      <Play size={16} />
                    </div>
                  </div>
                  <span className="absolute bottom-2 right-2 bg-black/80 text-[#F2EFE7] font-mono text-[9px] px-1.5 py-0.5 rounded">
                    12:15
                  </span>
                </div>
                <div className="space-y-1">
                  <span className="font-mono text-[10px] text-[#263B2B] block uppercase">ORGANIC PATHOLOGY LAB</span>
                  <h4 className="font-serif text-lg text-[#F2EFE7] leading-snug">
                    Fixed Copper Application: Timing & Leaf Wetness Management
                  </h4>
                </div>
                <p className="text-xs text-[#F2EFE7]/60 font-sans">
                  How copper octanoate creates a protective barrier before rain events without phytotoxicity.
                </p>
              </div>

              <div className="p-6 rounded-xl bg-[#F2EFE7]/5 border border-[#F2EFE7]/10 space-y-4 hover:border-[#A16D4D]/50 transition-colors">
                <div className="relative aspect-video rounded overflow-hidden bg-black">
                  <img src="/specimen_001.jpg" alt="Video thumbnail" className="w-full h-full object-cover opacity-60" />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-10 h-10 rounded-full bg-[#65715A] flex items-center justify-center text-[#F2EFE7]">
                      <Play size={16} />
                    </div>
                  </div>
                  <span className="absolute bottom-2 right-2 bg-black/80 text-[#F2EFE7] font-mono text-[9px] px-1.5 py-0.5 rounded">
                    06:30
                  </span>
                </div>
                <div className="space-y-1">
                  <span className="font-mono text-[10px] text-[#65715A] block uppercase">AGRONOMY BRIEF</span>
                  <h4 className="font-serif text-lg text-[#F2EFE7] leading-snug">
                    Bottom Foliar Pruning & Drip Irrigation Transition
                  </h4>
                </div>
                <p className="text-xs text-[#F2EFE7]/60 font-sans">
                  Preventing rain-splash spore transmission by stripping infected lower 12 inches of foliage.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 12. "ASK PLANTDOC" (SPECIMEN INTELLIGENCE) */}
        {/* ============================================================== */}
        <section id="ch-ask" className="py-24 px-6 bg-[#171612] text-[#F2EFE7] border-t border-[#F2EFE7]/10">
          <div className="max-w-5xl mx-auto space-y-12">
            <div className="text-center space-y-3">
              <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                11 / SPECIMEN INTELLIGENCE
              </span>
              <h2 className="text-4xl sm:text-7xl font-serif font-light tracking-tight text-[#F2EFE7]">
                Ask the plant.
              </h2>
              <p className="text-sm text-[#F2EFE7]/70 font-sans max-w-md mx-auto">
                Not a generic chatbot. An intelligence attached directly to the physical anatomy of the specimen.
              </p>
            </div>

            {/* Questions to ask */}
            <div className="flex flex-wrap justify-center gap-3 font-mono text-xs">
              {[
                'What changed since last observation?',
                'Will this spread to neighboring tomatoes?',
                'Can I consume the fruit from this plant?',
              ].map((q, idx) => (
                <button
                  key={q}
                  onClick={() => setSelectedQuestion(idx)}
                  className={`px-4 py-2 rounded border transition-all cursor-pointer ${
                    selectedQuestion === idx
                      ? 'bg-[#F2EFE7] text-[#11130F] font-bold border-[#F2EFE7]'
                      : 'bg-black/40 text-[#F2EFE7] border-[#F2EFE7]/20 hover:border-[#F2EFE7]'
                  }`}
                >
                  "{q}"
                </button>
              ))}
            </div>

            {/* Specimen Center with Radiating Spatial Beacons */}
            <div className="relative max-w-3xl mx-auto aspect-[16/10] rounded-2xl overflow-hidden border border-[#F2EFE7]/15 shadow-2xl bg-black">
              <img src="/specimen_001.jpg" alt="Ask PlantDoc specimen" className="w-full h-full object-cover opacity-75" />

              {/* Spatial Beacons responding to Question */}
              {selectedQuestion === 0 && (
                <>
                  <div className="absolute top-[28%] left-[40%] -translate-x-1/2 -translate-y-1/2 flex items-center gap-3">
                    <span className="w-3 h-3 rounded-full bg-[#A16D4D] animate-ping" />
                    <div className="bg-black/90 p-2.5 rounded border border-[#A16D4D] font-mono text-[10px] text-[#F2EFE7] max-w-xs shadow-xl">
                      <strong className="text-[#A16D4D] block">LESION RADIAL EXPANSION:</strong>
                      Target spot expanded +2.4mm interveinally over the last 8 days due to persistent dew.
                    </div>
                  </div>
                  <div className="absolute bottom-[20%] left-[25%] flex items-center gap-3">
                    <span className="w-2.5 h-2.5 rounded-full bg-[#4A6741]" />
                    <div className="bg-black/90 p-2.5 rounded border border-[#4A6741] font-mono text-[10px] text-[#F2EFE7] max-w-xs shadow-xl">
                      <strong className="text-[#4A6741] block">CHLOROPHYLL INDEX:</strong>
                      Basal petiole tissue maintains 94.2% healthy green reflectance.
                    </div>
                  </div>
                </>
              )}

              {selectedQuestion === 1 && (
                <div className="absolute top-[35%] left-[50%] -translate-x-1/2 -translate-y-1/2 bg-black/90 p-4 rounded-xl border border-[#A16D4D] font-mono text-xs text-[#F2EFE7] max-w-md shadow-2xl">
                  <strong className="text-[#A16D4D] text-sm block mb-1">CONTAGION RISK: ELEVATED</strong>
                  Alternaria conidia are wind-borne and splash-dispersed. If overhead sprinklers are used, spores will transfer to adjacent Solanaceae within 48 hours. Switch immediately to drip irrigation.
                </div>
              )}

              {selectedQuestion === 2 && (
                <div className="absolute top-[35%] left-[50%] -translate-x-1/2 -translate-y-1/2 bg-black/90 p-4 rounded-xl border border-[#263B2B] font-mono text-xs text-[#F2EFE7] max-w-md shadow-2xl">
                  <strong className="text-[#263B2B] text-sm block mb-1">FRUIT CONSUMPTION: SAFE</strong>
                  Early Blight primarily affects leaves and stems. Unblemished tomatoes from this plant remain completely safe for human consumption. Discard only fruit displaying sunken dark rot at the stem calyx.
                </div>
              )}
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 13. LIVING KNOWLEDGE GRAPH */}
        {/* ============================================================== */}
        <section id="ch-graph" className="py-24 px-6 max-w-7xl mx-auto border-t border-[#11130F]/10">
          <div className="max-w-3xl mb-12 space-y-3">
            <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
              12 / KNOWLEDGE GRAPH
            </span>
            <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#11130F]">
              The botanical ontology.
            </h2>
            <p className="text-sm text-[#11130F]/70 font-sans">
              Every specimen observation connects to an ontological graph linking taxonomy, fungal biology,
              microclimate thresholds, and organic treatments. Click any node to inspect its evidence dossier.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            {/* Interactive Graph Canvas / SVG */}
            <div className="lg:col-span-7 relative aspect-[4/3] rounded-2xl overflow-hidden bg-[#11130F] border border-[#11130F]/20 shadow-2xl p-6 flex items-center justify-center">
              {/* SVG Connecting Links */}
              <svg className="absolute inset-0 w-full h-full pointer-events-none">
                <line x1="50%" y1="50%" x2="25%" y2="30%" stroke="#263B2B" strokeWidth="1.5" strokeDasharray="3 3" />
                <line x1="50%" y1="50%" x2="75%" y2="30%" stroke="#A16D4D" strokeWidth="1.5" />
                <line x1="50%" y1="50%" x2="30%" y2="75%" stroke="#65715A" strokeWidth="1.5" />
                <line x1="50%" y1="50%" x2="70%" y2="75%" stroke="#B8860B" strokeWidth="1.5" />
              </svg>

              {/* Node 1: Specimen */}
              <button
                onClick={() => setActiveGraphNode('specimen')}
                className={`absolute top-[26%] left-[20%] p-3 rounded-full font-mono text-[10px] transition-all cursor-pointer ${
                  activeGraphNode === 'specimen'
                    ? 'bg-[#263B2B] text-[#F2EFE7] ring-4 ring-[#263B2B]/40 scale-110'
                    : 'bg-[#11130F] text-[#F2EFE7] border border-[#263B2B]'
                }`}
              >
                SOLANUM LYCOPERSICUM
              </button>

              {/* Node 2: Pathogen (Center) */}
              <button
                onClick={() => setActiveGraphNode('pathogen')}
                className={`absolute top-[46%] left-[44%] p-4 rounded-full font-mono text-xs transition-all cursor-pointer ${
                  activeGraphNode === 'pathogen'
                    ? 'bg-[#A16D4D] text-[#F2EFE7] ring-4 ring-[#A16D4D]/40 scale-115'
                    : 'bg-[#11130F] text-[#A16D4D] border-2 border-[#A16D4D]'
                }`}
              >
                ALTERNARIA SOLANI
              </button>

              {/* Node 3: Symptom */}
              <button
                onClick={() => setActiveGraphNode('symptom')}
                className={`absolute top-[26%] right-[16%] p-3 rounded-full font-mono text-[10px] transition-all cursor-pointer ${
                  activeGraphNode === 'symptom'
                    ? 'bg-[#B8860B] text-[#F2EFE7] ring-4 ring-[#B8860B]/40 scale-110'
                    : 'bg-[#11130F] text-[#F2EFE7] border border-[#B8860B]'
                }`}
              >
                TARGET LESIONS
              </button>

              {/* Node 4: Environment */}
              <button
                onClick={() => setActiveGraphNode('environment')}
                className={`absolute bottom-[20%] left-[22%] p-3 rounded-full font-mono text-[10px] transition-all cursor-pointer ${
                  activeGraphNode === 'environment'
                    ? 'bg-[#65715A] text-[#F2EFE7] ring-4 ring-[#65715A]/40 scale-110'
                    : 'bg-[#11130F] text-[#F2EFE7] border border-[#65715A]'
                }`}
              >
                HUMIDITY &gt;85%
              </button>

              {/* Node 5: Treatment */}
              <button
                onClick={() => setActiveGraphNode('treatment')}
                className={`absolute bottom-[20%] right-[18%] p-3 rounded-full font-mono text-[10px] transition-all cursor-pointer ${
                  activeGraphNode === 'treatment'
                    ? 'bg-[#4A6741] text-[#F2EFE7] ring-4 ring-[#4A6741]/40 scale-110'
                    : 'bg-[#11130F] text-[#F2EFE7] border border-[#4A6741]'
                }`}
              >
                COPPER OCTANOATE
              </button>
            </div>

            {/* Right Node Dossier Inspector */}
            <div className="lg:col-span-5 p-8 rounded-2xl bg-white border border-[#11130F]/10 shadow-lg space-y-4">
              <div className="flex items-center justify-between border-b border-[#11130F]/10 pb-3">
                <span className="font-mono text-[10px] text-[#A16D4D] font-bold uppercase tracking-wider">
                  NODE TYPE: {KNOWLEDGE_GRAPH[activeGraphNode]?.type}
                </span>
                <span className="font-mono text-xs text-[#263B2B] font-semibold">
                  {KNOWLEDGE_GRAPH[activeGraphNode]?.evidenceWeight}
                </span>
              </div>
              <h3 className="font-serif text-2xl font-bold text-[#11130F]">
                {KNOWLEDGE_GRAPH[activeGraphNode]?.name}
              </h3>
              <p className="text-sm text-[#11130F]/70 font-sans leading-relaxed">
                {KNOWLEDGE_GRAPH[activeGraphNode]?.description}
              </p>
              <div className="pt-2 font-mono text-[11px] text-[#65715A]">
                <span>CONNECTED RELATIONSHIPS: </span>
                <span className="font-bold text-[#11130F]">
                  {KNOWLEDGE_GRAPH[activeGraphNode]?.links.join(' · ').toUpperCase()}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 14. THE MACHINE ROOM (ARCHITECTURE PIPELINE & PARTICLES) */}
        {/* ============================================================== */}
        <section id="ch-observatory" className="py-24 px-6 bg-[#11130F] text-[#F2EFE7] border-t border-[#F2EFE7]/10 relative">
          <div className="max-w-7xl mx-auto space-y-12">
            <div className="text-center max-w-2xl mx-auto space-y-3">
              <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
                13 / THE MACHINE ROOM
              </span>
              <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-tight text-[#F2EFE7]">
                A living system architecture.
              </h2>
              <p className="text-xs font-mono text-[#65715A]">
                Watch visual tokens travel from raw image capture to verified clinical discovery.
              </p>
            </div>

            {/* Architecture Pipeline Flow */}
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3 font-mono text-xs text-center">
              {[
                { step: '01', name: 'IMAGE INPUT', latency: '2ms' },
                { step: '02', name: 'VISION GATE', latency: '8ms' },
                { step: '03', name: 'SEGMENTER', latency: '14ms' },
                { step: '04', name: 'TAXONOMY', latency: '9ms' },
                { step: '05', name: 'PATHOLOGY', latency: '12ms' },
                { step: '06', name: 'GRAD-CAM', latency: '7ms' },
                { step: '07', name: 'SOLUTIONS', latency: '22ms' },
              ].map((stage) => (
                <div
                  key={stage.step}
                  className="p-3.5 rounded-lg bg-[#F2EFE7]/5 border border-[#F2EFE7]/10 space-y-1 hover:border-[#A16D4D] transition-colors"
                >
                  <span className="text-[10px] text-[#A16D4D] font-bold">{stage.step}</span>
                  <p className="font-bold text-[#F2EFE7] text-[11px]">{stage.name}</p>
                  <span className="text-[9px] text-[#65715A] block">{stage.latency}</span>
                </div>
              ))}
            </div>

            {/* Particle Transformation Canvas */}
            <div className="relative max-w-4xl mx-auto h-72 rounded-2xl overflow-hidden border border-[#F2EFE7]/15 bg-black/60 shadow-2xl flex items-center justify-center">
              <canvas ref={particleCanvasRef} className="absolute inset-0 w-full h-full pointer-events-none" />
              <div className="relative z-10 text-center space-y-2 pointer-events-none">
                <span className="font-mono text-[10px] text-[#A16D4D] uppercase tracking-widest block">
                  PARTICLE DISINTEGRATION MATRIX
                </span>
                <p className="font-serif text-2xl text-[#F2EFE7] italic">
                  "The leaf dissolves into mathematical particles, then re-assembles into knowledge."
                </p>
              </div>
            </div>

            {/* Live Model Telemetry Specs */}
            <div className="p-6 rounded-xl bg-black/40 border border-[#F2EFE7]/10 font-mono text-xs grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
              <div>
                <span className="text-[#65715A] block">MODEL BACKBONE</span>
                <span className="text-[#F2EFE7] font-bold">ConvNeXt + Swin-B</span>
              </div>
              <div>
                <span className="text-[#65715A] block">INFERENCE LATENCY</span>
                <span className="text-[#263B2B] font-bold">42ms (TensorRT)</span>
              </div>
              <div>
                <span className="text-[#65715A] block">OOD REJECTION</span>
                <span className="text-[#A16D4D] font-bold">Mahalanobis Active</span>
              </div>
              <div>
                <span className="text-[#65715A] block">FEATURE TENSORS</span>
                <span className="text-[#F2EFE7] font-bold">14×14 Convolutional</span>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* 15. FINAL QUIET CTA & SEAMLESS TRANSITION */}
        {/* ============================================================== */}
        <section className="py-32 px-6 max-w-5xl mx-auto text-center space-y-8 select-none">
          <span className="font-mono text-xs tracking-widest text-[#65715A] uppercase block">
            PLANTDOC AI // FINAL INVOCATION
          </span>

          <h2 className="text-5xl sm:text-8xl font-serif font-light tracking-tight text-[#11130F] leading-none">
            LOOK
            <br />
            <span className="italic font-normal text-[#263B2B]">CLOSER.</span>
          </h2>

          <div className="font-mono text-xs text-[#65715A] tracking-widest space-x-4">
            <span>SEE</span>
            <span>·</span>
            <span>UNDERSTAND</span>
            <span>·</span>
            <span>TRACK</span>
            <span>·</span>
            <span>DISCOVER</span>
          </div>

          <div className="pt-4">
            <button
              onClick={triggerAppTransition}
              className="inline-flex items-center gap-3 px-8 py-4 rounded-full bg-[#11130F] text-[#F2EFE7] font-mono text-sm tracking-wider uppercase hover:bg-[#263B2B] transition-all transform hover:scale-105 shadow-2xl cursor-pointer"
            >
              <span>Open PlantDoc</span>
              <ArrowRight size={16} />
            </button>
          </div>
        </section>

        {/* Minimal Footer */}
        <footer className="border-t border-[#11130F]/10 py-8 px-6 text-center font-mono text-xs text-[#65715A]">
          <p>PLANTDOC AI — COMPUTER VISION & BOTANICAL DECISION SUPPORT SYSTEM</p>
        </footer>

      </div>
    </MotionConfig>
  );
}
