import React from 'react';

interface TickProps {
  className?: string;
  variant?: "default" | "success";
}

export const Tick: React.FC<TickProps> = ({ className, variant = "default" }) => {
  return (
    <div className={`relative overflow-hidden ${className}`}
         style={{ width: '24px', height: '24px' }}>
      <div className={`absolute ${variant === "success" ? "inset-[8.33%]" : "inset-[12.5%_16.67%]"}`}>
        {variant === "default" && (
          <div className="absolute" style={{ inset: '-5.56% -6.25%' }}>
            <svg width="100%" height="100%" viewBox="0 0 24 24" fill="none">
              <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41L9 16.17z"
                    fill="#FA6400"/>
            </svg>
          </div>
        )}
        {variant === "success" && (
          <svg width="100%" height="100%" viewBox="0 0 24 24" fill="none">
            <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41L9 16.17z"
                  fill="#19A300"/>
          </svg>
        )}
      </div>
    </div>
  );
};