export interface WorkListItem {
  name: string
  meta?: string
  tags?: string[]
  link?: string
  slug?: string
}

export interface WorkGroup {
  heading: string
  items: string[]
}

export interface WorkSection {
  id: string
  no: string
  title: string
  tagline: string
  items?: WorkListItem[]
  groups?: WorkGroup[]
  awards?: string[]
  footer?: string
}

export interface WorksLang {
  title: string
  closeLabel: string
  openLabel: string
  hint: string
  awardsLabel: string
  visitLabel: string
  detailPlaceholder: string
  phImageLabel: string
  phButtonLabel: string
  countLabel: (n: number) => string
  sections: WorkSection[]
}

// No personal cover images shipped; typographic placeholders render cleanly.
export const SECTION_COVERS: Record<string, string> = {}

const EN_WORKS: WorksLang = {
  title: 'Projects',
  closeLabel: 'Close project details',
  openLabel: 'View project details',
  hint: 'Keep scrolling',
  awardsLabel: 'Highlights',
  visitLabel: 'View Project',
  detailPlaceholder:
    'Detailed write-up and media placeholder. Replace with your own project screenshots or repository link.',
  phImageLabel: 'Project media placeholder',
  phButtonLabel: 'Project link placeholder',
  countLabel: (n) => `${n} project${n === 1 ? '' : 's'}`,
  sections: [
    {
      id: 'shelflife',
      no: '01',
      title: 'SHELFLIFE',
      tagline: 'AI-Augmented Curation Engine',
      items: [
        {
          name: 'SHELFLIFE — AI-Augmented Curation Engine',
          meta: '3-person team · Hackathon-winning',
          tags: ['React', 'Vite', 'Tailwind CSS', 'Node.js', 'Socket.io', 'MongoDB', 'LLM API'],
          slug: 'shelflife',
        },
      ],
      footer: 'Frontend Lead · 3D Interface · Real-time Multiplayer & GenAI',
    },
    {
      id: 'ecommerce-sales',
      no: '02',
      title: 'E-Commerce Analysis',
      tagline: 'Sales Analysis & Prediction',
      items: [
        {
          name: 'E-Commerce Sales Analysis & Prediction',
          meta: 'Team ML pipeline',
          tags: ['Python', 'Pandas', 'NumPy', 'Scikit-Learn', 'Matplotlib', 'Seaborn'],
          slug: 'ecommerce-sales-analysis',
        },
      ],
      footer: 'EDA · Feature Engineering · Random Forest Classification & Regression',
    },
    {
      id: 'nextgen-upi',
      no: '03',
      title: 'NextGen UPI 3.0',
      tagline: 'Payment & Wallet System',
      items: [
        {
          name: 'NextGen UPI 3.0 — Payment & Wallet System',
          meta: 'Team digital wallet platform',
          tags: ['Backend Architecture', 'DBMS', 'Secure API Integration'],
          slug: 'nextgen-upi',
        },
      ],
      footer: 'P2P Transfers · QR-Code Payments · Admin Analytics Dashboard',
    },
  ],
}

export const WORKS: Record<'zh' | 'en', WorksLang> = {
  en: EN_WORKS,
  zh: EN_WORKS,
}
