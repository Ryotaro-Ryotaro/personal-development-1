import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { useNavigate } from 'react-router'

import { ApiError } from '../../../api/client'
import { Button } from '../../../components/Button/Button'
import { FormMessage } from '../../../components/FormMessage/FormMessage'
import { TextField } from '../../../components/TextField/TextField'
import { deleteAccount } from '../api'
import styles from '../pages/SettingsPage.module.css'

type Values = { password: string; understood: boolean }

export function DeleteAccountForm() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    control,
    setError: setFieldError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ defaultValues: { password: '', understood: false } })
  const understood = useWatch({ control, name: 'understood' })

  const onSubmit = handleSubmit(async ({ password }) => {
    setError(null)
    if (!password) {
      setFieldError('password', { message: 'パスワードを入力してください' })
      return
    }
    try {
      await deleteAccount(password)
      queryClient.clear()
      navigate('/login', { replace: true, state: { notice: 'アカウントを削除しました。' } })
    } catch (e) {
      if (e instanceof ApiError && e.fieldErrors().password) {
        setFieldError('password', { message: e.fieldErrors().password })
      } else {
        setError(e instanceof ApiError ? e.message : '通信に失敗しました。')
      }
    }
  })

  return (
    <form className={styles.form} onSubmit={onSubmit} noValidate>
      <p className={styles.note}>
        アカウントを削除すると、スターと、あなたが書いたコメントが消えます。返信が付いているコメントは「削除されたコメント」と表示だけ残ります。元には戻せません。
      </p>
      <TextField
        label="パスワード"
        type="password"
        autoComplete="current-password"
        error={errors.password?.message}
        {...register('password')}
      />
      <label className={styles.checkbox}>
        <input type="checkbox" {...register('understood')} />
        元に戻せないことを理解しました
      </label>
      {error && <FormMessage>{error}</FormMessage>}
      <div>
        <Button type="submit" variant="secondary" disabled={!understood || isSubmitting}>
          アカウントを削除
        </Button>
      </div>
    </form>
  )
}
