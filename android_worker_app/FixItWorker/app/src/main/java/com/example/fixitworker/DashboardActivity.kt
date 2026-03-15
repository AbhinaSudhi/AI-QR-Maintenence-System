package com.example.fixitworker

import android.content.Intent
import android.os.Bundle
import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.appcompat.app.AppCompatActivity
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import com.bumptech.glide.Glide
import com.example.fixitworker.databinding.ActivityDashboardBinding
import com.example.fixitworker.databinding.ItemTaskBinding
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

class DashboardActivity : AppCompatActivity() {
    private lateinit var binding: ActivityDashboardBinding
    private var workerId: Int = -1
    private var specialization: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityDashboardBinding.inflate(layoutInflater)
        setContentView(binding.root)

        workerId = intent.getIntExtra("worker_id", -1)
        specialization = intent.getStringExtra("specialization") ?: ""

        binding.rvTasks.layoutManager = LinearLayoutManager(this)
        fetchTasks()
    }

    private fun fetchTasks() {
        RetrofitClient.instance.getTasks(specialization).enqueue(object : Callback<TasksResponse> {
            override fun onResponse(call: Call<TasksResponse>, response: Response<TasksResponse>) {
                if (response.isSuccessful) {
                    val tasks = response.body()?.tasks ?: emptyList()
                    binding.rvTasks.adapter = TaskAdapter(tasks) { task ->
                        val intent = Intent(this@DashboardActivity, TaskDetailActivity::class.java)
                        intent.putExtra("task_id", task.id)
                        intent.putExtra("worker_id", workerId)
                        startActivity(intent)
                    }
                }
            }
            override fun onFailure(call: Call<TasksResponse>, t: Throwable) {}
        })
    }
}

class TaskAdapter(private val tasks: List<Task>, private val onClick: (Task) -> Unit) :
    RecyclerView.Adapter<TaskAdapter.ViewHolder>() {

    class ViewHolder(val binding: ItemTaskBinding) : RecyclerView.ViewHolder(binding.root)

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val binding = ItemTaskBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return ViewHolder(binding)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val task = tasks[position]
        holder.binding.tvTitle.text = "Unit ${task.flatId} - ${task.category}"
        holder.binding.tvDesc.text = task.description
        holder.binding.root.setOnClickListener { onClick(task) }
    }

    override fun getItemCount() = tasks.size
}
