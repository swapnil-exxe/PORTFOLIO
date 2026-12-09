import { motion } from 'framer-motion'
import { SOCIAL_ICONS } from './SocialIcons'
import { FOCUS_POINTS } from '../data/focusPoints'

interface ContactLink {
  id: keyof typeof SOCIAL_ICONS
  label: string
  display: string
  href?: string
  isPlaceholder?: boolean
}

const CONTACT_LINKS: ContactLink[] = [
  {
    id: 'mail',
    label: 'Email Swapnil Patil',
    display: 'swapni15x@gmail.com',
    href: 'mailto:swapni15x@gmail.com',
  },
  {
    id: 'phone',
    label: 'Call Swapnil Patil',
    display: '+91 7020169379',
    href: 'tel:+917020169379',
  },
  {
    id: 'linkedin',
    label: 'LinkedIn (Placeholder)',
    display: 'LinkedIn — [Placeholder: Add profile URL]',
    isPlaceholder: true,
  },
  {
    id: 'github',
    label: 'GitHub (Placeholder)',
    display: 'GitHub — [Placeholder: Add profile URL]',
    isPlaceholder: true,
  },
]

interface ResumeGroup {
  heading?: string
  sub?: string
  items?: string[]
  contactLinks?: ContactLink[]
}

interface ResumeEntry {
  id?: string
  period: string
  place: string
  role?: string
  points?: string[]
  groups?: ResumeGroup[]
}

const RESUME_ENTRIES: ResumeEntry[] = [
  {
    id: 'education',
    period: 'September 2024 – June 2028 (Expected)',
    place: 'Sardar Patel Institute of Technology (SPIT), Mumbai',
    role: 'Bachelor of Technology (B.Tech) in Computer Science and Engineering',
    points: [
      'Third-year undergraduate',
      'Minor: Entrepreneurship and Innovation (E&I)',
    ],
  },
  {
    id: 'skills',
    period: 'Technical Stack',
    place: 'Technical Skills',
    role: 'Languages, Data Analysis, Core CS & Tools',
    points: [
      'Programming languages: Python, Java, JavaScript, SQL, HTML, CSS',
      'Libraries & data analysis: Pandas, NumPy, Matplotlib, Data Analytics',
      'Core computer science: Data Structures and Algorithms (DSA), Database Management Systems (DBMS), Operating Systems',
      'Developer tools: Git, GitHub, VS Code, Jupyter Notebook, Google Colab',
      'Problem solving: LeetCode',
    ],
  },
  {
    id: 'responsibility-fashion',
    period: 'Positions of Responsibility & Achievement',
    place: 'Mudra Fashion Committee',
    role: 'Core Member & Model',
    points: [
      'Represented the college fashion team as a runway model in inter-collegiate competitions. The team won first prize.',
      'Coordinated with designers, choreographers, and teammates on stage presentation and event execution.',
      'Achievement — First Prize, Inter-Collegiate Fashion Show: Recognized for creative coordination and runway presentation against visiting university teams.',
    ],
  },
  {
    id: 'responsibility-media',
    period: 'Campus Media & Events',
    place: 'OCULUS & SPark Media Committee',
    groups: [
      {
        heading: 'Video Editor — OCULUS National Techno-Cultural Fest',
        items: [
          'Conceptualized and edited promotional teasers, event recaps, and digital content for the college festival.',
          'Worked with marketing and creative teams to deliver video assets on tight deadlines.',
        ],
      },
      {
        heading: 'Videographer & Content Editor — SPark Media Committee',
        items: [
          'Covered campus events through photography, video, and short-form content.',
          'Organized media logistics and created reels, aftermovies, and digital documentation for official college social channels.',
        ],
      },
    ],
  },
  {
    id: 'contact',
    period: 'Mumbai, Maharashtra',
    place: 'Contact & Profiles',
    role: 'Open to internships, collaborations & engineering roles',
    groups: [
      {
        contactLinks: CONTACT_LINKS,
      },
    ],
  },
]

const POINT_ORDER = FOCUS_POINTS

const EASE = [0.22, 1, 0.36, 1] as const
const containerV = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08, delayChildren: 0.03 } },
}
const itemV = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.65, ease: EASE } },
}

function Group({ group }: { group: ResumeGroup }) {
  return (
    <motion.div className="tl-group" variants={itemV}>
      {group.heading && (
        <div className="tl-group-head">
          <span>{group.heading}</span>
          {group.sub && <span className="tl-group-sub">{group.sub}</span>}
        </div>
      )}
      {group.items && (
        <ul className="tl-points">
          {group.items.map((it, i) => (
            <li key={i}>{it}</li>
          ))}
        </ul>
      )}
      {group.contactLinks && (
        <ul className="tl-contact-list">
          {group.contactLinks.map((c) => {
            const Icon = SOCIAL_ICONS[c.id]
            return (
              <li key={c.id} className="tl-contact-item">
                {c.href ? (
                  <a className="tl-contact-link" href={c.href} aria-label={c.label}>
                    <Icon className="tl-contact-icon" aria-hidden="true" />
                    <span>{c.display}</span>
                  </a>
                ) : (
                  <span className="tl-contact-placeholder" aria-label={c.label}>
                    <Icon className="tl-contact-icon" aria-hidden="true" />
                    <span>{c.display}</span>
                  </span>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </motion.div>
  )
}

function Entry({ entry, index }: { entry: ResumeEntry; index: number }) {
  return (
    <motion.div
      id={entry.id}
      className="tl-entry"
      data-point={POINT_ORDER[index]}
      variants={containerV}
      initial="hidden"
      whileInView="show"
      viewport={{ once: true, margin: '-10% 0px -10% 0px' }}
    >
      <motion.span className="tl-dot" variants={itemV} aria-hidden="true" />
      <div className="tl-body">
        <motion.div className="tl-period" variants={itemV}>
          {entry.period}
        </motion.div>
        <motion.div className="tl-head" variants={itemV}>
          <h3 className="tl-place">{entry.place}</h3>
        </motion.div>
        {entry.role && (
          <motion.div className="tl-role" variants={itemV}>
            {entry.role}
          </motion.div>
        )}
        {entry.points && (
          <motion.ul className="tl-points" variants={itemV}>
            {entry.points.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </motion.ul>
        )}
        {entry.groups && entry.groups.map((g, i) => <Group key={i} group={g} />)}
      </div>
    </motion.div>
  )
}

export default function Resume({ lang: _lang }: { lang: 'en' | 'zh' }) {
  return (
    <section id="resume" className="resume" aria-label="Résumé">
      <div className="resume-inner">
        <h2 className="section-title">Résumé</h2>
        <div className="timeline">
          {RESUME_ENTRIES.map((e, i) => (
            <Entry key={e.id || i} entry={e} index={i} />
          ))}
        </div>
      </div>
    </section>
  )
}
