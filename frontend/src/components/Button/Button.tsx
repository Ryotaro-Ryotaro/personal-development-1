import type { ButtonHTMLAttributes } from 'react'

import styles from './Button.module.css'

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  /** primary: 黒い地に白い文字（1 画面に 1 つ）。secondary: 線で囲む。text: 文字だけ */
  variant?: 'primary' | 'secondary' | 'text'
  fullWidth?: boolean
}

export function Button({
  variant = 'primary',
  fullWidth = false,
  className,
  type = 'button',
  ...props
}: Props) {
  const classes = [styles.button, styles[variant], fullWidth ? styles.fullWidth : '', className]
  return <button type={type} className={classes.filter(Boolean).join(' ')} {...props} />
}
