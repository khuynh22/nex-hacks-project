import React from 'react';
import Link from 'next/link';
import { AgentCard } from '../components/AgentCard';
import { Tick } from '../components/Tick';

// Icon components
const EyeIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
    <path d="M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5zM12 17c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5zm0-8c-1.66 0-3 1.34-3 3s1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z"
          fill="currentColor"/>
  </svg>
);

const ArchitectureIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
    <path d="M6.36 18.78L6.61 21l1.62-1.54l2.77-2.77l-1.54-1.62L6.36 18.78zM17.64 5.22L17.39 3l-1.62 1.54l-2.77 2.77l1.54 1.62L17.64 5.22z"
          fill="currentColor"/>
    <rect x="11" y="7" width="2" height="10" fill="currentColor"/>
    <rect x="7" y="11" width="10" height="2" fill="currentColor"/>
  </svg>
);

const InspectIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
    <path d="M21 6H3c-1.1 0-2 .9-2 2v8c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zM4 16V8h16v8H4z"
          fill="currentColor"/>
    <rect x="6" y="10" width="2" height="4" fill="currentColor"/>
    <rect x="9" y="11" width="2" height="2" fill="currentColor"/>
    <rect x="12" y="10" width="2" height="4" fill="currentColor"/>
    <rect x="15" y="9" width="2" height="6" fill="currentColor"/>
  </svg>
);

const IdeaIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
    <path d="M9 21c0 .5.4 1 1 1h4c.6 0 1-.5 1-1v-1H9v1zm3-19C8.1 2 5 5.1 5 9c0 2.4 1.2 4.5 3 5.7V17c0 .5.4 1 1 1h6c.6 0 1-.5 1-1v-2.3c1.8-1.3 3-3.4 3-5.7 0-3.9-3.1-7-7-7z"
          fill="currentColor"/>
  </svg>
);

const ArrowIcon = () => (
  <svg width="47" height="47" viewBox="0 0 47 47" fill="none">
    <path d="M35 23.5L15 23.5M35 23.5L28 16.5M35 23.5L28 30.5"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"/>
  </svg>
);

export default function Home() {
  return (
    <div className="bg-white min-h-screen relative w-full">
      {/* Navigation */}
      <nav className="absolute top-[73px] right-[145px] flex gap-[34px] items-center border-none">
        <Link href="/dashboard" className="h-[19px] relative">
          <p className="font-medium text-[16px] text-gray-900 hover:text-violet-600 cursor-pointer transition-colors">
            Dashboard
          </p>
        </Link>
        <div className="h-[19px] relative">
          <p className="font-normal text-[16px] text-gray-600 hover:text-violet-600 cursor-pointer transition-colors">
            Analytics
          </p>
        </div>
      </nav>

      {/* Hero Section */}
      <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[1068px] flex flex-col gap-[68px] items-center">
        <div className="flex flex-col gap-[19px] items-start text-center w-full">
          <h1 className="gradient-text font-medium text-[80px] leading-normal tracking-[1.6px] w-[1068px]">
            AI-Driven Decisions for Supply Chain
          </h1>
          <p className="font-normal text-[#4c4c4c] text-[20px] leading-[33px] tracking-[0.72px] w-full">
            A physics-aware supply chain control plane. It moves global logistics from reactive to resilient.
          </p>
        </div>

        {/* CTA Button */}
        <div className="inline-grid grid-cols-[max-content] grid-rows-[max-content] items-start justify-items-start leading-[0]">
          <Link href="/dashboard">
            <button className="bg-gradient-to-b from-[#497cff] to-[#001664] flex h-[70px] items-center justify-center px-[32px] py-[22px] rounded-[8px] text-white hover:opacity-90 transition-opacity">
              <span className="font-normal text-[20px] text-center">
                Start analyzing
              </span>
            </button>
          </Link>
        </div>
      </div>

      {/* Agent Workflow Section */}
      <div className="absolute left-[145px] top-[662px] flex flex-col gap-[21px] items-center">
        <p className="font-bold text-[20px] text-black">
          Agent Workflow
        </p>

        {/* Workflow Cards */}
        <div className="flex gap-[64px] items-center">
          <AgentCard
            icon={<EyeIcon />}
            title="Observer"
            description="Collecting and analyzing data"
          />

          <ArrowIcon />

          <AgentCard
            icon={<ArchitectureIcon />}
            title="Architect"
            description="Designing risk mitigation strategy"
          />

          <ArrowIcon />

          <AgentCard
            icon={<InspectIcon />}
            title="Skeptical"
            description="Challenging and validating solutions"
          />

          <ArrowIcon />

          <AgentCard
            icon={<IdeaIcon />}
            title="Strategist"
            description="Synthesizing final recommendations"
          />
        </div>

        {/* Status Indicators */}
        <div className="flex flex-col items-center w-full">
          <div className="flex items-center justify-between w-full">
            <div className="flex gap-[14px] items-center">
              <Tick variant="default" />
              <p className="font-medium text-[#fa6400] text-[14px]">
                If risk &gt; 12%, loop back to Observer &amp; Architect
              </p>
            </div>
            <div className="flex gap-[14px] items-center">
              <Tick variant="success" />
              <p className="font-medium text-[#19a300] text-[14px]">
                If risk &lt; 12%, proceed with execution
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Logo */}
      <div className="absolute left-[145px] top-[73px] flex items-center">
        <span className="font-semibold text-[28px] text-gray-900 tracking-tight" style={{ fontFamily: 'var(--font-space-grotesk)' }}>
          ch
        </span>
        <span className="font-bold text-[28px] tracking-tight gradient-text" style={{ fontFamily: 'var(--font-space-grotesk)' }}>
          AI
        </span>
        <span className="font-semibold text-[28px] text-gray-900 tracking-tight" style={{ fontFamily: 'var(--font-space-grotesk)' }}>
          n
        </span>
      </div>
    </div>
  );
}