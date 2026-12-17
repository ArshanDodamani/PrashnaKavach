import React from 'react'
import { CourseScope } from '../types'

export const DEFAULT_COURSE_OPTIONS: CourseScope[] = [
  { department: 'CSE', scheme_year: 2022, semester: 5, course_code: '22CS51', course_title: 'Software Project Management' },
  { department: 'CSE', scheme_year: 2025, semester: 5, course_code: '25CS51', course_title: 'Software Project Management & Agile Engineering' },
  { department: 'CSE', scheme_year: 2022, semester: 3, course_code: '22CS32', course_title: 'Data Structures & Applications' },
  { department: 'ME', scheme_year: 2022, semester: 5, course_code: '22ME51', course_title: 'Design of Machine Elements' },
  { department: 'ECE', scheme_year: 2025, semester: 5, course_code: '25EC51', course_title: 'Digital Signal Processing' },
]

interface SubjectScopeSelectorProps {
  value: CourseScope
  onChange: (scope: CourseScope) => void
  options?: CourseScope[]
}

export const SubjectScopeSelector: React.FC<SubjectScopeSelectorProps> = ({
  value,
  onChange,
  options = DEFAULT_COURSE_OPTIONS,
}) => {
  const departments = Array.from(new Set(options.map((o) => o.department)))
  const schemes = Array.from(
    new Set(
      options
        .filter((o) => o.department === value.department)
        .map((o) => o.scheme_year)
    )
  ).sort()
  const semesters = Array.from(
    new Set(
      options
        .filter(
          (o) =>
            o.department === value.department &&
            o.scheme_year === value.scheme_year
        )
        .map((o) => o.semester)
    )
  ).sort()
  const courses = options.filter(
    (o) =>
      o.department === value.department &&
      o.scheme_year === value.scheme_year &&
      o.semester === value.semester
  )

  const handleDepartmentChange = (dept: string) => {
    const match = options.find((o) => o.department === dept) || options[0]
    onChange(match)
  }

  const handleSchemeChange = (scheme: number) => {
    const match =
      options.find(
        (o) => o.department === value.department && o.scheme_year === scheme
      ) || options[0]
    onChange(match)
  }

  const handleSemesterChange = (sem: number) => {
    const match =
      options.find(
        (o) =>
          o.department === value.department &&
          o.scheme_year === value.scheme_year &&
          o.semester === sem
      ) || options[0]
    onChange(match)
  }

  const handleCourseChange = (code: string) => {
    const match =
      courses.find((o) => o.course_code === code) || courses[0] || options[0]
    onChange(match)
  }

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-4">
      <div>
        <label className="text-[11px] font-semibold text-[#64748B] block mb-1">
          Department / Branch
        </label>
        <select
          value={value.department}
          onChange={(e) => handleDepartmentChange(e.target.value)}
          className="w-full bg-white border border-[#E2E8F0] focus:border-[#465CC8] rounded-lg px-2.5 py-2 text-xs text-[#192B45] outline-none"
        >
          {departments.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="text-[11px] font-semibold text-[#64748B] block mb-1">
          Academic Scheme
        </label>
        <select
          value={value.scheme_year}
          onChange={(e) => handleSchemeChange(Number(e.target.value))}
          className="w-full bg-white border border-[#E2E8F0] focus:border-[#465CC8] rounded-lg px-2.5 py-2 text-xs text-[#192B45] outline-none"
        >
          {schemes.map((s) => (
            <option key={s} value={s}>
              {s} Scheme
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="text-[11px] font-semibold text-[#64748B] block mb-1">
          Semester
        </label>
        <select
          value={value.semester}
          onChange={(e) => handleSemesterChange(Number(e.target.value))}
          className="w-full bg-white border border-[#E2E8F0] focus:border-[#465CC8] rounded-lg px-2.5 py-2 text-xs text-[#192B45] outline-none"
        >
          {semesters.map((sem) => (
            <option key={sem} value={sem}>
              Semester {sem}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="text-[11px] font-semibold text-[#64748B] block mb-1">
          Subject / Course Code
        </label>
        <select
          value={value.course_code}
          onChange={(e) => handleCourseChange(e.target.value)}
          className="w-full bg-white border border-[#E2E8F0] focus:border-[#465CC8] rounded-lg px-2.5 py-2 text-xs text-[#192B45] outline-none"
        >
          {courses.map((c) => (
            <option key={c.course_code} value={c.course_code}>
              {c.course_code} · {c.course_title}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}
