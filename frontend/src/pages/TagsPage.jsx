import ListPage from '../components/ListPage'
import { useTagStore } from '../stores/tagStore'

export default function TagsPage() {
  return (
    <ListPage
      title="Tags"
      singular="tag"
      useStore={useTagStore}
      deleteNote=" It will also be removed from your matches."
    />
  )
}
