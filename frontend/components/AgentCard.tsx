import React from 'react';

interface AgentCardProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  className?: string;
}

export const AgentCard: React.FC<AgentCardProps> = ({
  icon,
  title,
  description,
  className = ""
}) => {
  return (
    <div className={`
      bg-white
      flex flex-col
      gap-[10px]
      h-[127px]
      items-center
      justify-center
      px-[15px]
      py-[5px]
      relative
      rounded-[14px]
      shadow-[1px_4px_20px_0px_rgba(0,0,0,0.1)]
      ${className}
    `}>
      <div className="relative flex-shrink-0" style={{ width: '24px', height: '24px' }}>
        {icon}
      </div>
      <div className="flex flex-col gap-[4px] items-center justify-center text-center"
           style={{ width: '135px' }}>
        <p className="font-medium text-[16px] text-black w-full">
          {title}
        </p>
        <p className="font-normal text-[#4c4c4c] text-[14px] w-full">
          {description}
        </p>
      </div>
    </div>
  );
};