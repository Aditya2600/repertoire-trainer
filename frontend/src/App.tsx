import { Route, Routes } from 'react-router-dom'
import TopNav from './components/TopNav'
import Dashboard from './pages/Dashboard'
import Courses from './pages/Courses'
import CourseDetail from './pages/CourseDetail'
import ChapterDetail from './pages/ChapterDetail'
import Trainer from './pages/Trainer'

export default function App() {
  return (
    <div className="flex min-h-full flex-col">
      <TopNav />
      <div className="flex-1">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/courses" element={<Courses />} />
          <Route path="/courses/:courseId" element={<CourseDetail />} />
          <Route path="/chapters/:chapterId" element={<ChapterDetail />} />
          <Route path="/train/:lineId" element={<Trainer />} />
          <Route
            path="*"
            element={<div className="p-10 text-center text-slate-500">Not found</div>}
          />
        </Routes>
      </div>
    </div>
  )
}
