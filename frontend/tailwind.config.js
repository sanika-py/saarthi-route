/** @type {import('tailwindcss').Config} */
module.exports = {
    // `overline` is a Tailwind utility; without this an app's own eyebrow-label class draws a line above the text.
    blocklist: ["overline"],
    darkMode: ["class"],
    content: [
    "./src/**/*.{js,jsx,ts,tsx}",
    "./public/index.html"
  ],
  theme: {
    extend: {
      borderRadius: {
        lg: 'var(--radius)',
        md: 'calc(var(--radius) - 2px)',
        sm: 'calc(var(--radius) - 4px)',
        'sa-small': 'var(--radius-small)',
        'sa-card': 'var(--radius-card)',
        'sa-large': 'var(--radius-large)',
        'sa-pill': 'var(--radius-pill)'
      },
      fontSize: {
        'sa-caption': ['var(--text-caption)', { lineHeight: '1.4' }],
        'sa-nav': ['var(--text-nav)', { lineHeight: '1.2' }],
        'sa-label': ['var(--text-label)', { lineHeight: '1.4' }],
        'sa-body': ['var(--text-body)', { lineHeight: '1.55' }],
        'sa-section': ['var(--text-section)', { lineHeight: '1.35' }],
        'sa-metric': ['var(--text-metric)', { lineHeight: '1.1' }],
        'sa-title-sm': ['var(--text-title-sm)', { lineHeight: '1.2' }],
        'sa-title': ['var(--text-title)', { lineHeight: '1.2' }]
      },
      boxShadow: {
        'sa-lift': 'var(--shadow-lift)'
      },
      colors: {
        background: 'hsl(var(--background))',
        foreground: 'hsl(var(--foreground))',
        card: {
          DEFAULT: 'hsl(var(--card))',
          foreground: 'hsl(var(--card-foreground))'
        },
        popover: {
          DEFAULT: 'hsl(var(--popover))',
          foreground: 'hsl(var(--popover-foreground))'
        },
        primary: {
          DEFAULT: 'hsl(var(--primary))',
          foreground: 'hsl(var(--primary-foreground))'
        },
        secondary: {
          DEFAULT: 'hsl(var(--secondary))',
          foreground: 'hsl(var(--secondary-foreground))'
        },
        muted: {
          DEFAULT: 'hsl(var(--muted))',
          foreground: 'hsl(var(--muted-foreground))'
        },
        accent: {
          DEFAULT: 'hsl(var(--accent))',
          foreground: 'hsl(var(--accent-foreground))'
        },
        destructive: {
          DEFAULT: 'hsl(var(--destructive))',
          foreground: 'hsl(var(--destructive-foreground))'
        },
        sa: {
          ink: 'var(--color-ink)',
          white: 'var(--color-white)',
          muted: 'var(--color-muted)',
          'muted-strong': 'var(--color-muted-strong)',
          line: 'var(--color-line)',
          peach: 'var(--color-peach)',
          mint: 'var(--color-mint)',
          lavender: 'var(--color-lavender)',
          sky: 'var(--color-sky)',
          backdrop: 'var(--color-brand-backdrop)'
        },
        border: 'hsl(var(--border))',
        input: 'hsl(var(--input))',
        ring: 'hsl(var(--ring))',
        chart: {
          '1': 'hsl(var(--chart-1))',
          '2': 'hsl(var(--chart-2))',
          '3': 'hsl(var(--chart-3))',
          '4': 'hsl(var(--chart-4))',
          '5': 'hsl(var(--chart-5))'
        }
      },
      keyframes: {
        'accordion-down': {
          from: {
            height: '0'
          },
          to: {
            height: 'var(--radix-accordion-content-height)'
          }
        },
        'accordion-up': {
          from: {
            height: 'var(--radix-accordion-content-height)'
          },
          to: {
            height: '0'
          }
        }
      },
      animation: {
        'accordion-down': 'accordion-down 0.2s ease-out',
        'accordion-up': 'accordion-up 0.2s ease-out'
      }
    }
  },
  plugins: [require("tailwindcss-animate")],
};