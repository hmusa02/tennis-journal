import ListPage from '../components/ListPage'
import { useCourtStore } from '../stores/courtStore'

export default function CourtsPage() {
  return <ListPage title="Courts" singular="court" useStore={useCourtStore} withSurface />
}
