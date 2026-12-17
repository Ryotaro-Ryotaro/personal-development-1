import type { components } from './schema'

/** API の型（OpenAPI から自動生成した schema.d.ts の別名）。 */
export type Schemas = components['schemas']
export type Me = Schemas['Me']
export type Field = Schemas['Field']
export type Subject = Schemas['Subject']
export type SubjectDetail = Schemas['SubjectDetail']
export type UnitDetail = Schemas['UnitDetail']
export type TopicDetail = Schemas['TopicDetail']
export type EditorTopic = Schemas['EditorTopic']
export type EditorTopicListItem = Schemas['EditorTopicList']
export type EditorTopicPage = Schemas['PaginatedEditorTopicListList']
export type EditorTopicWrite = Schemas['EditorTopicWriteRequest']
export type UploadedImage = Schemas['UploadedImage']
export type TopicListItem = Schemas['TopicListItem']
export type TopicListPage = Schemas['PaginatedTopicListItemList']
export type StarState = Schemas['StarState']
