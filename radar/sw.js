self.onpush=e=>{
 const a=e.data.json()
 e.waitUntil(self.registration.showNotification(a.job?"Новая заявка":a.id?'ДТП • '+['Север Москвы','Мытищи','Королёв','Пушкино'][a.z]:'Север • Проверка',{body:a.msg,tag:a.job?'job':a.id||'test',icon:'./icon.png'}))
}
self.onnotificationclick=e=>{e.notification.close();e.waitUntil(clients.openWindow(e.notification.tag.includes('/')?'/radar/dtp/':'/radar/'))}
