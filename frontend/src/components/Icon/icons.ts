/**
 * 使う Material Symbols のアイコン（@material-symbols/svg-400 の SVG）。
 * ここに書いたものだけが画面のファイルに入る（全部のアイコンのフォントを読み込まずに済む）。
 */
import add from '@material-symbols/svg-400/outlined/add.svg?raw'
import arrowBack from '@material-symbols/svg-400/outlined/arrow_back.svg?raw'
import chevronRight from '@material-symbols/svg-400/outlined/chevron_right.svg?raw'
import close from '@material-symbols/svg-400/outlined/close.svg?raw'
import contentCopy from '@material-symbols/svg-400/outlined/content_copy.svg?raw'
import deleteIcon from '@material-symbols/svg-400/outlined/delete.svg?raw'
import edit from '@material-symbols/svg-400/outlined/edit.svg?raw'
import editNote from '@material-symbols/svg-400/outlined/edit_note.svg?raw'
import image from '@material-symbols/svg-400/outlined/image.svg?raw'
import keyboardArrowDown from '@material-symbols/svg-400/outlined/keyboard_arrow_down.svg?raw'
import keyboardArrowUp from '@material-symbols/svg-400/outlined/keyboard_arrow_up.svg?raw'
import reply from '@material-symbols/svg-400/outlined/reply.svg?raw'
import search from '@material-symbols/svg-400/outlined/search.svg?raw'
import settings from '@material-symbols/svg-400/outlined/settings.svg?raw'
import starFill from '@material-symbols/svg-400/outlined/star-fill.svg?raw'
import star from '@material-symbols/svg-400/outlined/star.svg?raw'
import upload from '@material-symbols/svg-400/outlined/upload.svg?raw'

export const icons = {
  add,
  arrow_back: arrowBack,
  chevron_right: chevronRight,
  close,
  content_copy: contentCopy,
  delete: deleteIcon,
  edit,
  edit_note: editNote,
  image,
  keyboard_arrow_down: keyboardArrowDown,
  keyboard_arrow_up: keyboardArrowUp,
  reply,
  search,
  settings,
  star,
  star_fill: starFill,
  upload,
} as const

export type IconName = keyof typeof icons
