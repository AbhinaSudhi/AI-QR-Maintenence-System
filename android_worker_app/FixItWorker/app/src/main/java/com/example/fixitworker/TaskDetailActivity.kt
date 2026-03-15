package com.example.fixitworker

import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.bumptech.glide.Glide
import com.example.fixitworker.databinding.ActivityTaskDetailBinding
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

class TaskDetailActivity : AppCompatActivity() {
    private lateinit var binding: ActivityTaskDetailBinding
    private var taskId: Int = -1
    private var workerId: Int = -1

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityTaskDetailBinding.inflate(layoutInflater)
        setContentView(binding.root)

        taskId = intent.getIntExtra("task_id", -1)
        workerId = intent.getIntExtra("worker_id", -1)

        fetchTaskDetails()

        binding.btnAccept.setOnClickListener { acceptTask() }
        binding.btnResolve.setOnClickListener { resolveTask() }
    }

    private fun fetchTaskDetails() {
        // We reuse the list fetch or would have a specific GET /api/task/{id}
        // For simplicity, we'll assume the task data was passed or we fetch list again
        // Here we just mock the detail populate if list fetch isn't ideal
    }

    private fun acceptTask() {
        val request = TaskActionRequest(taskId, workerId)
        RetrofitClient.instance.acceptTask(request).enqueue(object : Callback<ActionResponse> {
            override fun onResponse(call: Call<ActionResponse>, response: Response<ActionResponse>) {
                if (response.isSuccessful) {
                    binding.btnAccept.visibility = View.GONE
                    binding.btnResolve.visibility = View.VISIBLE
                    Toast.makeText(this@TaskDetailActivity, "Task Accepted", Toast.LENGTH_SHORT).show()
                }
            }
            override fun onFailure(call: Call<ActionResponse>, t: Throwable) {}
        })
    }

    private fun resolveTask() {
        val request = TaskActionRequest(taskId)
        RetrofitClient.instance.resolveTask(request).enqueue(object : Callback<ActionResponse> {
            override fun onResponse(call: Call<ActionResponse>, response: Response<ActionResponse>) {
                if (response.isSuccessful) {
                    Toast.makeText(this@TaskDetailActivity, "Task Resolved", Toast.LENGTH_SHORT).show()
                    finish()
                }
            }
            override fun onFailure(call: Call<ActionResponse>, t: Throwable) {}
        })
    }
}
